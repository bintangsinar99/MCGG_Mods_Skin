r"""
MCGG PC Full Commander Skin Swapper (Model + Animations + Interactions + VFX + Voice/SFX).
Patches ONLY external copies of 4 visual-only Document config bundles inside D:\Gim\MCGG\MCGG_Mods_Skin\bundles\:
  1. MCHeroCostume.unity3d          (Model, Rig, Lobby Showcase, Music, Icon, Audio IDs)
  2. HeroSkinInteraction_MC.unity3d (Chessboard Hero Drag/Place/Taunt/Lookback Interactions & Voices)
  3. HeroSkinInteraction.unity3d    (Lobby Tap/Idle Interactions & Voices)
  4. GameResAlternative_MC.unity3d  (All Attack/Skill/Hit VFX Overrides)

MCAnimation.unity3d is intentionally excluded because it is read by lockstep battle logic
(NeedSlay / m_aniTime); modifying it causes <OutSyncExitGame> desync ("Error tidak diketahui").
Vanilla game files remain 100% untouched (immune to updater.exe & tgrpdownloader.dll).
"""

import json
import os
import re
import struct

import bundle_repacker as br

MOD_ROOT = os.path.dirname(os.path.abspath(__file__))
BUNDLES_DIR = os.path.join(MOD_ROOT, "bundles")
STATE_FILE = os.path.join(MOD_ROOT, "full_swaps.json")
CHESSBOARD_STATE_FILE = os.path.join(MOD_ROOT, "chessboard_swap.json")
DEFAULT_CHESSBOARD_ID = 1900011
SPIRIT_SANCTUARY_ID = 1900561
SPIRIT_SANCTUARY_NIGHT_ID = 190056199

TARGET_TABLES = [
    "MCHeroCostume.unity3d",
    "HeroSkinInteraction_MC.unity3d",
    "HeroSkinInteraction.unity3d",
    "GameResAlternative_MC.unity3d",
]

UNSAFE_LOCKSTEP_TABLES = [
    "MCAnimation.unity3d",
]

CHESSBOARD_TABLES = [
    "IndividualMapSkin.unity3d",
    "MCMapinteraction.unity3d",
]


def _find_minipatch_bytes(bundle_name: str):
    """Returns the newest active hotfix .bytes path under dragon2017/mini_patch, or None."""
    stem = os.path.splitext(os.path.basename(bundle_name))[0]
    target_lower = f"{stem}.bytes".lower()
    mp_root = os.path.join(br.get_game_data(), "dragon2017", "mini_patch")
    if not os.path.isdir(mp_root):
        return None
    best = None
    best_mtime = -1.0
    for dp, _, fns in os.walk(mp_root):
        if os.path.basename(dp).lower() != "windows":
            continue
        # Ensure this mini_patch version folder is active if __active marker exists at patch-slot root
        slot_dir = os.path.dirname(os.path.dirname(dp))
        active_marker = os.path.join(slot_dir, "__active")
        if os.path.isdir(slot_dir) and not os.path.exists(active_marker):
            continue
        for f in fns:
            if f.lower() == target_lower:
                fp = os.path.join(dp, f)
                mt = os.path.getmtime(fp)
                if mt > best_mtime:
                    best_mtime = mt
                    best = fp
    return best


def _extract_textasset_bundle(bundle_name: str):
    path = br.find_game_bundle(bundle_name)
    header, node_blobs = br.read_unityfs(path)
    cab_name, cab_flags, cab = node_blobs[0]
    sf = br.parse_serialized_file(cab)
    e = sf["endian"]
    data_off = sf["data_off"]
    ta_obj = next(o for o in sf["objs"] if o["cid"] == 49)
    raw_ta = cab[data_off + ta_obj["byte_start"]: data_off + ta_obj["byte_start"] + ta_obj["byte_sz"]]
    ta_name, pos = br._read_u_str(raw_ta, 0, e)
    slen = struct.unpack_from(e + "I", raw_ta, pos)[0]
    payload = raw_ta[pos + 4: pos + 4 + slen]
    tail = raw_ta[pos + 4 + slen:]

    hotfix_bytes = _find_minipatch_bytes(bundle_name)
    if hotfix_bytes:
        with open(hotfix_bytes, "rb") as hf:
            payload = hf.read()

    return {
        "filename": os.path.basename(path),
        "bytes_filename": os.path.splitext(os.path.basename(path))[0] + ".bytes",
        "header": header,
        "node_blobs": node_blobs,
        "sf": sf,
        "ta_obj": ta_obj,
        "ta_name": ta_name,
        "payload": payload,
        "tail": tail,
    }


def _save_textasset_bundle(ctx: dict, new_payload: bytes, out_dir: str = BUNDLES_DIR) -> str:
    sf = ctx["sf"]
    e = sf["endian"]
    data_off = sf["data_off"]
    cab_name, cab_flags, dst_cab = ctx["node_blobs"][0]

    # Rebuild TextAsset: m_Name (aligned4) + script_len (u32) + payload + pad4
    pad_ta = (4 - (len(new_payload) % 4)) % 4
    new_ta = (
        br._write_u_str(ctx["ta_name"], e)
        + struct.pack(e + "I", len(new_payload))
        + new_payload
        + (b"\x00" * pad_ta)
    )

    new_hdr = bytearray(dst_cab[:data_off])
    new_data = bytearray()
    for o in sf["objs"]:
        pad = (8 - (len(new_data) % 8)) % 8
        if pad:
            new_data.extend(b"\x00" * pad)
        new_start = len(new_data)
        if o["pid"] == ctx["ta_obj"]["pid"]:
            blob = new_ta
        else:
            blob = dst_cab[data_off + o["byte_start"]: data_off + o["byte_start"] + o["byte_sz"]]
        new_data.extend(blob)
        struct.pack_into(e + "II", new_hdr, o["entry_pos"] + 8, new_start, len(blob))

    struct.pack_into(">I", new_hdr, 4, data_off + len(new_data))
    new_cab = bytes(new_hdr + new_data)

    new_nodes = [(cab_name, cab_flags, new_cab)] + ctx["node_blobs"][1:]
    out_path = os.path.join(out_dir, ctx["filename"])
    br.write_unityfs(out_path, ctx["header"], new_nodes)

    # Also write raw .bytes so dragon2017/mini_patch hotfix .bytes overrides are intercepted too
    bytes_fn = ctx.get("bytes_filename")
    if bytes_fn:
        with open(os.path.join(out_dir, bytes_fn), "wb") as bf:
            bf.write(new_payload)

    return out_path


def parse_mc_hero_costume_rows(payload: bytes):
    """
    Parses ALL 384 rows in MCHeroCostume.bytes ($mulonggame_table_1 format '1'),
    including 5-digit, 7-digit painted (6xxxxxx), and 8-digit newer (10xxxxxx / 64xxxxxx) skin IDs.
    Returns dict: skin_id -> {start, end, hero_id, model, label, is_painted, is_default}
    """
    if not payload.startswith(b"$mulonggame_table_1\x001"):
        raise ValueError("Format MCHeroCostume tidak dikenali.")

    # Step 1: Primary split on 0.085f (7b 14 ae 3d) validated by bitmask[14:16] == 00 00
    marker = b"\x7b\x14\xae\x3d"
    starts = [29]
    pos = 29
    while True:
        idx = payload.find(marker, pos)
        if idx == -1:
            break
        nxt = idx + 4
        # Handle rows where 0.085f is followed by 1.0f (e.g. before Paquito 47191)
        if nxt + 4 < len(payload) and payload[nxt:nxt + 4] == b"\x00\x00\x80\x3f":
            nxt += 4
        if nxt + 24 <= len(payload) and payload[nxt + 14:nxt + 16] == b"\x00\x00":
            sid, hid = struct.unpack_from("<II", payload, nxt + 16)
            if 1 <= hid <= 9999 and 100 <= sid <= 999999999:
                starts.append(nxt)
        pos = idx + 4

    # Step 2: Split any merged segments (rows ending in *_video or different scale float like 0.06f)
    all_starts = []
    for i, s in enumerate(starts):
        e = starts[i + 1] if i + 1 < len(starts) else len(payload)
        all_starts.append(s)
        chunk = payload[s:e]
        if len(chunk) > 900:
            off = 60
            while off < len(chunk) - 24:
                if (
                    chunk[off + 14:off + 16] == b"\x00\x00"
                    and (chunk[off] & 0x07) == 0x07
                    and chunk[off + 2] == 0x03
                ):
                    s2, h2 = struct.unpack_from("<II", chunk, off + 16)
                    if 100 <= s2 <= 999999999 and 50 <= h2 <= 9999 and str(h2) in str(s2):
                        all_starts.append(s + off)
                        off += 60
                        continue
                off += 1

    all_starts = sorted(set(all_starts))

    rows = {}
    for i, rstart in enumerate(all_starts):
        rend = all_starts[i + 1] if i + 1 < len(all_starts) else len(payload)
        if rend - rstart < 32:
            continue
        skin_id, hero_id = struct.unpack_from("<II", payload, rstart + 16)
        chunk = payload[rstart:rend]
        # Capture all modern MCGG Commander skins (hero_qishou_*)
        m_model = re.search(rb"hero_qishou_[A-Za-z0-9_]+", chunk)
        if m_model and 1000 <= skin_id <= 999999999:
            model_name = m_model.group(0).decode("ascii", "ignore")
            m_tag = re.search(rb"icon_SkinCorner_([A-Za-z0-9_]+)", chunk)
            raw_tag = m_tag.group(1).decode("ascii", "ignore") if m_tag else ""
            # Friendly corner tag aliases for Chinese internal names
            tag_alias = {
                "qumoshi": "EXORCIST",
                "Zhentenghuanshou": "ZENITH",
                "Nuyanjiamian": "SUPREME",
            }
            display_tag = tag_alias.get(raw_tag, raw_tag)
            is_painted = (6000000 <= skin_id < 7000000) or (60000000 <= skin_id < 70000000)
            is_default = (not is_painted) and model_name.lower().endswith("_skin")

            # Official rarity grade column is uint32 at chunk[28:32]
            grade = struct.unpack_from("<I", chunk, 28)[0] if len(chunk) >= 32 else 1
            has_music = (b"MC_Music_Maincity_Theme" in chunk) or (b"Play_MC_Maincity_" in chunk)
            has_fx = (b"_video" in chunk) or (b"FX_Ani_MLBC_SceneShow" in chunk)

            # Compute true in-game rarity score (higher = rarer/higher tier)
            if is_default:
                tier_score = 0
                tier_name = "DEFAULT"
            elif grade == 5 or raw_tag == "LEGEND":
                tier_score = 100
                tier_name = display_tag or "LEGEND"
            elif grade == 4:
                tier_score = 80
                tier_name = display_tag or "MYTHIC"
            elif grade == 3:
                tier_score = 65 if raw_tag == "COLLECTOR" else 60
                tier_name = display_tag or "EPIC"
            elif grade == 10 or raw_tag == "GOGOPASS":
                tier_score = 45
                tier_name = display_tag or "GOGOPASS"
            elif grade == 2:
                tier_score = 35 if raw_tag else 20
                tier_name = display_tag or "BASIC"
            elif grade == 6:
                if raw_tag:
                    tier_score = 25
                    tier_name = display_tag
                else:
                    tier_score = 12
                    tier_name = "BASIC"
            elif grade == 1:
                if raw_tag.startswith("S") and raw_tag[1:].isdigit():
                    tier_score = 25
                    tier_name = display_tag
                elif raw_tag == "COLLECTOR":
                    tier_score = 65
                    tier_name = "COLLECTOR"
                else:
                    tier_score = 15 if raw_tag else 10
                    tier_name = display_tag or "ELITE"
            else:
                # Rare/special high grade IDs (7, 8, 9, 21) -> judge by music/fx/tag
                tier_score = 50 if (has_music or has_fx) else 30
                tier_name = display_tag or f"TIER{grade}"

            # Fine tie-breakers: custom lobby music (+3), showcase FX/video (+2), non-painted base vs painted (+1 for painted of same tier)
            rank_tuple = (
                tier_score,
                1 if has_music else 0,
                1 if has_fx else 0,
                1 if is_painted else 0,
                len(chunk),
                skin_id,
            )

            tag_str = f" [{tier_name}]" if tier_name and tier_name != "DEFAULT" else ""
            painted_tag = " [PAINTED]" if is_painted else ""
            if skin_id not in rows:
                rows[skin_id] = {
                    "skin_id": skin_id,
                    "hero_id": hero_id,
                    "start": rstart,
                    "end": rend,
                    "model": model_name,
                    "grade": grade,
                    "tier_score": tier_score,
                    "tier_name": tier_name,
                    "rank_tuple": rank_tuple,
                    "is_painted": is_painted,
                    "is_default": is_default,
                    "label": f"{skin_id} - {model_name}{tag_str}{painted_tag}",
                }
    return rows


def list_commander_skins():
    ctx = _extract_textasset_bundle("MCHeroCostume.unity3d")
    rows = parse_mc_hero_costume_rows(ctx["payload"])
    names_map = _lookup_lang_strings([f"MCHeroCostume_mName_{sid}" for sid in rows.keys()])
    for r in rows.values():
        name = names_map.get(f"MCHeroCostume_mName_{r['skin_id']}", r["model"])
        r["name"] = name
        painted_tag = " [PAINTED]" if r["is_painted"] else ""
        r["label"] = f"[{r['tier_name']}] {name}{painted_tag}  ({r['skin_id']})"
    return sorted(rows.values(), key=lambda r: (r["hero_id"], r["skin_id"]))


def _swap_u32_in_bytes(buf: bytearray, id_a: int, id_b: int, offsets_a: list, offsets_b: list):
    ba = struct.pack("<I", id_a)
    bb = struct.pack("<I", id_b)
    for off in offsets_a:
        buf[off:off + 4] = bb
    for off in offsets_b:
        buf[off:off + 4] = ba


def _patch_mcherocostume(payload: bytes, swaps: dict) -> bytes:
    """swaps: dict[src_skin_id: int, dst_skin_id: int]"""
    rows = parse_mc_hero_costume_rows(payload)
    # Build replacement map by original row start offset
    replacements = {}
    for src_id, dst_id in swaps.items():
        if src_id not in rows or dst_id not in rows:
            raise ValueError(f"Skin ID tidak ditemukan di MCHeroCostume: {src_id} -> {dst_id}")
        src_r = rows[src_id]
        dst_r = rows[dst_id]
        cloned = bytearray(payload[dst_r["start"]:dst_r["end"]])
        # Preserve ONLY primary key m_ID at +16 so server skin ID matches; keep dst's model/VFX/audio/anim!
        struct.pack_into("<I", cloned, 16, src_id)
        # Strip painted-subskin flags/fields so Default Commander skin isn't hidden as a painted sub-variant
        if dst_r.get("is_painted") and (cloned[1] & 0x03) == 0x03 and (cloned[0] & 0x10):
            p2 = 32 + 1 + cloned[32]
            if p2 + 16 <= len(cloned) and struct.unpack_from("<I", cloned, p2 + 8)[0] == 1:
                cloned[1] &= ~0x03
                del cloned[p2 + 8: p2 + 16]
        replacements[src_r["start"]] = (src_r["end"], bytes(cloned))

    # Reassemble payload cleanly in ascending offset order
    out = bytearray()
    cur = 0
    for rstart in sorted(replacements.keys()):
        rend, new_bytes = replacements[rstart]
        out.extend(payload[cur:rstart])
        out.extend(new_bytes)
        cur = rend
    out.extend(payload[cur:])
    return bytes(out)


def _patch_interaction_mc(payload: bytes, swaps: dict) -> bytes:
    """Format '0': sequential 6-column rows. Swap skin_id u32 cleanly in-place."""
    buf = bytearray(payload)
    for src_id, dst_id in swaps.items():
        ba = struct.pack("<I", src_id)
        bb = struct.pack("<I", dst_id)
        offs_a, offs_b = [], []
        # Find exact skin_id occurrences (followed by interaction index 1..20 as u32)
        for needle, target_list in [(ba, offs_a), (bb, offs_b)]:
            pos = 29
            while True:
                f = buf.find(needle, pos)
                if f == -1:
                    break
                if f + 8 <= len(buf):
                    nxt = struct.unpack_from("<I", buf, f + 4)[0]
                    if 1 <= nxt <= 30:
                        target_list.append(f)
                pos = f + 1
        _swap_u32_in_bytes(buf, src_id, dst_id, offs_a, offs_b)
    return bytes(buf)


def _patch_gameres_alternative(payload: bytes, swaps: dict) -> bytes:
    """Format '0': 3-column rows (default_name_str, skin_id_u32, override_name_str)."""
    buf = bytearray(payload)
    for src_id, dst_id in swaps.items():
        ba = struct.pack("<I", src_id)
        bb = struct.pack("<I", dst_id)
        offs_a, offs_b = [], []
        for needle, target_list in [(ba, offs_a), (bb, offs_b)]:
            pos = 29
            while True:
                f = buf.find(needle, pos)
                if f == -1:
                    break
                # Validate next byte is a plausible string length (4..100) followed by ASCII
                if f + 6 <= len(buf):
                    slen = buf[f + 4]
                    ch = buf[f + 5]
                    if 4 <= slen <= 120 and 0x20 <= ch <= 0x7E:
                        target_list.append(f)
                pos = f + 1
        _swap_u32_in_bytes(buf, src_id, dst_id, offs_a, offs_b)
    return bytes(buf)


def _patch_indexed_footer(payload: bytes, swaps: dict, entry_stride: int) -> bytes:
    """Format '2': 8-byte footer header at u32 @29, followed by entries starting with skin_id (u32)."""
    if not payload.startswith(b"$mulonggame_table_1\x002"):
        return payload
    buf = bytearray(payload)
    idx_off = struct.unpack_from("<I", buf, 29)[0]
    if idx_off < 33 or idx_off + 8 >= len(buf):
        return payload

    for src_id, dst_id in swaps.items():
        offs_a, offs_b = [], []
        pos = idx_off + 8
        while pos + entry_stride <= len(buf):
            val = struct.unpack_from("<I", buf, pos)[0]
            if val == src_id:
                offs_a.append(pos)
            elif val == dst_id:
                offs_b.append(pos)
            pos += entry_stride
        _swap_u32_in_bytes(buf, src_id, dst_id, offs_a, offs_b)
    return bytes(buf)


def load_saved_swaps() -> dict:
    if not os.path.exists(STATE_FILE):
        return {}
    try:
        with open(STATE_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        return {int(k): int(v) for k, v in data.items()}
    except Exception:
        return {}


def save_swaps(swaps: dict):
    os.makedirs(MOD_ROOT, exist_ok=True)
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump({str(k): int(v) for k, v in swaps.items()}, f, indent=2)


def apply_all_full_swaps(swaps: dict):
    r"""
    Applies all Commander full skin swaps and writes patched config bundles to MCGG_Mods_Skin\bundles\.
    If swaps is empty, removes the patched config bundles from MCGG_Mods_Skin\bundles\.
    """
    save_swaps(swaps)
    os.makedirs(BUNDLES_DIR, exist_ok=True)

    for fn in UNSAFE_LOCKSTEP_TABLES:
        for ext_fn in (fn, os.path.splitext(fn)[0] + ".bytes"):
            p = os.path.join(BUNDLES_DIR, ext_fn)
            if os.path.exists(p):
                os.remove(p)

    if not swaps:
        for fn in TARGET_TABLES:
            for ext_fn in (fn, os.path.splitext(fn)[0] + ".bytes"):
                p = os.path.join(BUNDLES_DIR, ext_fn)
                if os.path.exists(p):
                    os.remove(p)
        return []

    written = []

    # 1. MCHeroCostume.unity3d
    c1 = _extract_textasset_bundle("MCHeroCostume.unity3d")
    written.append(_save_textasset_bundle(c1, _patch_mcherocostume(c1["payload"], swaps)))

    # 2. HeroSkinInteraction_MC.unity3d
    c2 = _extract_textasset_bundle("HeroSkinInteraction_MC.unity3d")
    written.append(_save_textasset_bundle(c2, _patch_interaction_mc(c2["payload"], swaps)))

    # 3. HeroSkinInteraction.unity3d (stride 12: skin_id u32, sub_id u32, offset u32)
    c3 = _extract_textasset_bundle("HeroSkinInteraction.unity3d")
    written.append(_save_textasset_bundle(c3, _patch_indexed_footer(c3["payload"], swaps, 12)))

    # 4. GameResAlternative_MC.unity3d
    c4 = _extract_textasset_bundle("GameResAlternative_MC.unity3d")
    written.append(_save_textasset_bundle(c4, _patch_gameres_alternative(c4["payload"], swaps)))

    return written


# =============================================================================
# CHESSBOARD (MAP) SKIN SUPPORT (IndividualMapSkin.unity3d & MCMapinteraction)
# =============================================================================

_CHESSBOARD_TAG_MAP = {
    "qumoshi": "EXORCIST",
    "Nuyanjiamian": "SUPREME",
    "Snk": "KOF/SNK",
}


def _bkdr31(s: str) -> int:
    h = 0
    for b in s.encode("utf-8"):
        h = (h * 31 + b) & 0xFFFFFFFF
    return h


def _lookup_lang_strings(keys):
    wanted = {_bkdr31(k): k for k in keys}
    found = {}
    for fn in ("AllLanguageIndonesian.unity3d", "AddLanguageIndonesian.unity3d"):
        try:
            lp = _extract_textasset_bundle(fn)["payload"]
            rc, _cc, off1, _off2 = struct.unpack_from("<4I", lp, 21)
            for i in range(rc):
                h, o = struct.unpack_from("<II", lp, off1 + 8 + i * 8)
                if h in wanted:
                    ln = 0
                    shift = 0
                    p = o
                    while True:
                        byte = lp[p]
                        p += 1
                        ln |= (byte & 0x7F) << shift
                        if not (byte & 0x80):
                            break
                        shift += 7
                    found[wanted[h]] = lp[p:p + ln].decode("utf-8", "replace")
        except Exception:
            continue
    return found


def list_chessboard_skins():
    """
    Parses all playable Chessboard (Map) skins from IndividualMapSkin.unity3d ($mulonggame_table_1 format '2')
    and resolves their official in-game display names from the game's localization tables.
    Returns a list sorted ascending by official rarity rank_tuple (Default at 0, Grade 6 LEGEND at -1).
    """
    ctx = _extract_textasset_bundle("IndividualMapSkin.unity3d")
    pl = ctx["payload"]
    if not pl.startswith(b"$mulonggame_table_1\x002"):
        raise ValueError("Format IndividualMapSkin tidak dikenali.")

    rc, _cc, idx_off = struct.unpack_from("<III", pl, 21)
    entries = [struct.unpack_from("<II", pl, idx_off + 8 + i * 8) for i in range(rc)]

    boards = []
    for i, (key, off) in enumerate(entries):
        end = entries[i + 1][1] if i + 1 < len(entries) else idx_off
        chunk = pl[off:end]
        if len(chunk) < 8:
            continue
        map_id, grade = struct.unpack_from("<II", chunk, 0)
        m_map = re.search(rb"PVP_MLBC_[A-Za-z0-9_]+", chunk)
        if not m_map:
            continue
        map_bundle = m_map.group(0).decode("ascii", "ignore")
        if map_bundle.lower().endswith("demo"):
            continue

        m_tag = re.search(rb"icon_SkinCorner_([A-Za-z0-9_]+)", chunk)
        raw_tag = m_tag.group(1).decode("ascii", "ignore") if m_tag else ""
        display_tag = _CHESSBOARD_TAG_MAP.get(raw_tag, raw_tag)

        if grade == 6:
            tier_name = display_tag or "LEGEND"
            sub_rank = 3 if raw_tag == "LEGEND" else (2 if raw_tag == "Nuyanjiamian" else 1)
        elif grade == 5:
            tier_name = display_tag or "MAGICAL"
            sub_rank = 2 if raw_tag in ("ASPIRANTS", "Snk") else 1
        elif grade == 4:
            tier_name = display_tag or "COLLECTOR"
            sub_rank = 1
        elif grade == 3:
            tier_name = display_tag or "EPIC"
            sub_rank = 1
        elif grade == 2:
            tier_name = display_tag or "SPECIAL"
            sub_rank = 1
        elif grade == 1:
            tier_name = display_tag or "ELITE"
            sub_rank = 2 if raw_tag == "GOGOPASS" else (1 if raw_tag == "ELITE" else 0)
        else:
            tier_name = "DEFAULT"
            sub_rank = 0

        boards.append({
            "skin_id": key,
            "map_id": map_id,
            "grade": grade,
            "tier_name": tier_name,
            "map_bundle": map_bundle,
            "rank_tuple": (grade, sub_rank, key),
            "is_default": (key == DEFAULT_CHESSBOARD_ID),
        })

    names_map = _lookup_lang_strings([f"IndividualMapSkin_mMapName_{b['skin_id']}" for b in boards])
    for b in boards:
        name = names_map.get(f"IndividualMapSkin_mMapName_{b['skin_id']}", b["map_bundle"])
        b["name"] = name
        b["label"] = f"[G{b['grade']} {b['tier_name']}] {name}  ({b['skin_id']})"

    base_b = next((b for b in boards if b["skin_id"] == SPIRIT_SANCTUARY_ID), None)
    if base_b is not None:
        boards.append({
            "skin_id": SPIRIT_SANCTUARY_NIGHT_ID,
            "map_id": base_b["map_id"],
            "grade": base_b["grade"],
            "tier_name": base_b["tier_name"],
            "map_bundle": base_b["map_bundle"],
            "rank_tuple": (base_b["grade"], base_b["rank_tuple"][1], SPIRIT_SANCTUARY_NIGHT_ID),
            "is_default": False,
            "name": f"{base_b['name']} (Dunia Bawah)",
            "label": f"[G{base_b['grade']} {base_b['tier_name']}] {base_b['name']} (Dunia Bawah)  ({SPIRIT_SANCTUARY_ID}-N)",
        })

    boards.sort(key=lambda b: b["rank_tuple"])
    return boards


def load_chessboard_swap():
    if not os.path.exists(CHESSBOARD_STATE_FILE):
        return None
    try:
        with open(CHESSBOARD_STATE_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        val = data.get("dst_id")
        return int(val) if val is not None else None
    except Exception:
        return None


def save_chessboard_swap(dst_id):
    os.makedirs(MOD_ROOT, exist_ok=True)
    with open(CHESSBOARD_STATE_FILE, "w", encoding="utf-8") as f:
        json.dump({"dst_id": int(dst_id) if dst_id is not None else None}, f, indent=2)


def apply_chessboard_swap(dst_id):
    """
    Points Default Chessboard (1900011) in IndividualMapSkin.unity3d (and MCMapinteraction.unity3d
    if applicable) to `dst_id` inside D:\\Gim\\MCGG\\MCGG_Mods_Skin\\bundles\\.
    If `dst_id` is None or DEFAULT_CHESSBOARD_ID, removes patched chessboard bundles.
    """
    save_chessboard_swap(dst_id)
    os.makedirs(BUNDLES_DIR, exist_ok=True)

    if dst_id is None or int(dst_id) == DEFAULT_CHESSBOARD_ID:
        for fn in CHESSBOARD_TABLES:
            for ext_fn in (fn, os.path.splitext(fn)[0] + ".bytes"):
                p = os.path.join(BUNDLES_DIR, ext_fn)
                if os.path.exists(p):
                    os.remove(p)
        return []

    dst_id = int(dst_id)
    night_mode = (dst_id == SPIRIT_SANCTUARY_NIGHT_ID)
    real_dst_id = SPIRIT_SANCTUARY_ID if night_mode else dst_id
    written = []

    # 1. Patch IndividualMapSkin.unity3d by cloning real_dst_id's row while preserving Default's header (9001, grade=0, mapType=1, 2)
    c_map = _extract_textasset_bundle("IndividualMapSkin.unity3d")
    pl = c_map["payload"]
    if not pl.startswith(b"$mulonggame_table_1\x002"):
        raise ValueError("Format IndividualMapSkin tidak dikenali.")

    rc, _cc, idx_off = struct.unpack_from("<III", pl, 21)
    entries = [struct.unpack_from("<II", pl, idx_off + 8 + i * 8) for i in range(rc)]
    src_idx = next((i for i, (k, _) in enumerate(entries) if k == DEFAULT_CHESSBOARD_ID), None)
    dst_idx = next((i for i, (k, _) in enumerate(entries) if k == real_dst_id), None)

    if src_idx is None or dst_idx is None:
        raise ValueError(f"Chessboard ID tidak ditemukan di IndividualMapSkin: {real_dst_id}")

    src_off = entries[src_idx][1]
    src_hdr16 = pl[src_off:src_off + 16]
    dst_off = entries[dst_idx][1]
    dst_end = entries[dst_idx + 1][1] if dst_idx + 1 < rc else idx_off

    cloned = bytearray(pl[dst_off:dst_end])
    cloned[0:16] = src_hdr16

    if night_mode:
        # Pure visual animation clip override for Spirit Sanctuary (Dunia Bawah / Night):
        # - Lobby/Preview idle: FX_PVP_MLBC_063_DayIdle -> FX_PVP_MLBC_063_NightIdle
        # - Match enter -> idle: FX_PVP_MLBC_063_Open_InSide (empty idle) -> FX_PVP_MLBC_063_DayToNight -> FX_PVP_MLBC_063_NightIdle
        old_out = b"\x17FX_PVP_MLBC_063_DayIdle"
        new_out = b"\x19FX_PVP_MLBC_063_NightIdle"
        old_fight = b"\x01\x02\x1bFX_PVP_MLBC_063_Open_InSide\x010\x00"
        new_fight = b"\x01\x02\x1aFX_PVP_MLBC_063_DayToNight\x010\x01\x02\x19FX_PVP_MLBC_063_NightIdle\x010"
        raw_c = bytes(cloned)
        if raw_c.count(old_out) != 1 or raw_c.count(old_fight) != 1:
            raise ValueError("Pola animasi Spirit Sanctuary tidak cocok dengan format tabel terbaru.")
        cloned = bytearray(raw_c.replace(old_out, new_out, 1).replace(old_fight, new_fight, 1))

    row_data = pl[:idx_off]
    footer = bytearray(pl[idx_off:])
    new_row_off = idx_off
    new_idx_off = idx_off + len(cloned)
    struct.pack_into("<I", footer, 8 + src_idx * 8 + 4, new_row_off)

    new_pl = bytearray(row_data) + cloned + footer
    struct.pack_into("<I", new_pl, 29, new_idx_off)
    written.append(_save_textasset_bundle(c_map, bytes(new_pl)))

    # 2. Patch MCMapinteraction.unity3d if real_dst_id has special board interactions
    c_inter = _extract_textasset_bundle("MCMapinteraction.unity3d")
    inter_pl = c_inter["payload"]
    needle = struct.pack("<I", real_dst_id)
    inter_out = os.path.join(BUNDLES_DIR, "MCMapinteraction.unity3d")
    if needle in inter_pl:
        patched_inter = inter_pl.replace(needle, struct.pack("<I", DEFAULT_CHESSBOARD_ID))
        written.append(_save_textasset_bundle(c_inter, patched_inter))
    elif os.path.exists(inter_out):
        os.remove(inter_out)
    inter_bytes_out = os.path.join(BUNDLES_DIR, "MCMapinteraction.bytes")
    if os.path.exists(inter_bytes_out) and needle not in inter_pl:
        os.remove(inter_bytes_out)

    return written


if __name__ == "__main__":
    import sys
    if len(sys.argv) >= 2 and sys.argv[1] == "list":
        kw = sys.argv[2].lower() if len(sys.argv) >= 3 else ""
        for r in list_commander_skins():
            if not kw or kw in r["label"].lower():
                print(" ", r["label"])
    elif len(sys.argv) >= 3 and sys.argv[1] == "apply":
        src_id = int(sys.argv[2])
        dst_id = int(sys.argv[3])
        swaps = load_saved_swaps()
        swaps[src_id] = dst_id
        out_files = apply_all_full_swaps(swaps)
        print(f"[OK] Full Skin Swap {src_id} -> {dst_id} selesai! File ditulis:")
        for f in out_files:
            print("  ", f)
    elif len(sys.argv) >= 2 and sys.argv[1] == "clear":
        apply_all_full_swaps({})
        print("[OK] Semua Full Skin Swap dihapus (kembali vanilla).")
    else:
        print("Usage:")
        print("  py -3 full_skin_swapper.py list [keyword]")
        print("  py -3 full_skin_swapper.py apply <src_skin_id> <dst_skin_id>")
        print("  py -3 full_skin_swapper.py clear")
