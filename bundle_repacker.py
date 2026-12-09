r"""
Pure-Python UnityFS (Unity 2019.4.33f1) Skin Swap Repacker for MCGG PC.
Decompresses target skin .unity3d (LZMA or LZ4), rewrites its AssetBundle
m_Name / m_Container / m_AssetBundleName, root GameObject m_Name, and CAB name
to match the source (default) skin bundle, and saves a valid LZ4HC UnityFS
bundle into D:\Gim\MCGG\MCGG_Mods_Skin\bundles\<source_filename>.
"""

import ctypes
import json
import os
import re
import struct
import lzma
import lz4.block

MOD_ROOT = os.path.dirname(os.path.abspath(__file__))
BUNDLES_OUT_DIR = os.path.join(MOD_ROOT, "bundles")
GAME_PATH_CACHE = os.path.join(MOD_ROOT, "game_path.json")
_DEFAULT_GAME_DATA = r"D:\Gim\MCGG\MagicChessGoGo\MagicChessGoGo\MagicChessGoGo_Data"
_CACHED_PATHS = None


def _normalize_mcgg_root(path: str):
    """Given any folder/exe/data path inside an MCGG install, return {launcher_dir, launcher_exe, game_dir, game_data} or None."""
    if not path:
        return None
    p = os.path.abspath(path.strip().strip('"'))
    if os.path.isfile(p):
        p = os.path.dirname(p)

    # Probe upward up to 3 levels in case user/shortcut pointed to MagicChessGoGo_Data or launcher root
    candidates = [p]
    cur = p
    for _ in range(3):
        parent = os.path.dirname(cur)
        if parent and parent != cur:
            candidates.append(parent)
            cur = parent

    # Also probe immediate child MagicChessGoGo subfolder (standard launcher layout)
    candidates.extend([os.path.join(c, "MagicChessGoGo") for c in list(candidates)])

    for gd_cand in candidates:
        # Check if gd_cand is MagicChessGoGo.exe folder
        exe_p = os.path.join(gd_cand, "MagicChessGoGo.exe")
        data_p = os.path.join(gd_cand, "MagicChessGoGo_Data")
        if os.path.isfile(exe_p) and os.path.isdir(os.path.join(data_p, "StreamingAssets")):
            parent_dir = os.path.dirname(gd_cand)
            launcher_exe = os.path.join(parent_dir, "moontonmcgglauncher.exe")
            if os.path.isfile(launcher_exe):
                launcher_dir = parent_dir
            else:
                launcher_exe = os.path.join(gd_cand, "moontonmcgglauncher.exe")
                if os.path.isfile(launcher_exe):
                    launcher_dir = gd_cand
                else:
                    launcher_dir = gd_cand
                    launcher_exe = exe_p
            return {
                "launcher_dir": launcher_dir,
                "launcher_exe": launcher_exe,
                "game_dir": gd_cand,
                "game_data": data_p,
            }
    return None


def _get_fixed_drives():
    drives = []
    try:
        mask = ctypes.windll.kernel32.GetLogicalDrives()
        for i in range(26):
            if mask & (1 << i):
                drv = f"{chr(65 + i)}:\\"
                if ctypes.windll.kernel32.GetDriveTypeW(drv) == 3:  # DRIVE_FIXED
                    drives.append(drv)
    except Exception:
        pass
    return drives or ["C:\\", "D:\\"]


def _extract_paths_from_lnk(lnk_path: str):
    out = []
    try:
        with open(lnk_path, "rb") as f:
            raw = f.read()
        for pat in (rb"[A-Za-z]:\\[^\x00\"<>|\r\n]{3,240}",):
            for m in re.findall(pat, raw):
                out.append(m.decode("ascii", "ignore"))
        for m in re.findall(rb"(?:[A-Za-z]\x00:\x00\\\x00(?:[^\x00\r\n]\x00){3,240})", raw):
            out.append(m.decode("utf-16le", "ignore"))
    except Exception:
        pass
    return out


def _save_game_path_cache(paths: dict):
    try:
        with open(GAME_PATH_CACHE, "w", encoding="utf-8") as f:
            json.dump(paths, f, indent=2)
    except Exception:
        pass


def set_game_root(folder_or_exe: str):
    """Validates and saves a user-selected MCGG installation folder."""
    global _CACHED_PATHS, GAME_DATA
    res = _normalize_mcgg_root(folder_or_exe)
    if not res:
        return None
    _CACHED_PATHS = res
    GAME_DATA = res["game_data"]
    _save_game_path_cache(res)
    return res


def detect_game_paths(force_refresh: bool = False):
    """
    Auto-detects MCGG PC installation paths on any laptop/PC without manual config.
    Returns dict {launcher_dir, launcher_exe, game_dir, game_data} or None.
    """
    global _CACHED_PATHS, GAME_DATA
    if _CACHED_PATHS is not None and not force_refresh:
        if os.path.isdir(_CACHED_PATHS["game_data"]):
            return _CACHED_PATHS

    # 1. Cached game_path.json
    if not force_refresh and os.path.isfile(GAME_PATH_CACHE):
        try:
            with open(GAME_PATH_CACHE, "r", encoding="utf-8") as f:
                cached = json.load(f)
            res = _normalize_mcgg_root(cached.get("game_dir") or cached.get("game_data") or "")
            if res:
                _CACHED_PATHS = res
                GAME_DATA = res["game_data"]
                return res
        except Exception:
            pass

    candidates = []

    # 2. Sibling / parent relative to MOD_ROOT
    for rel in ("MagicChessGoGo", "..\\MagicChessGoGo", "..\\..\\MagicChessGoGo", "..\\MCGG\\MagicChessGoGo"):
        candidates.append(os.path.join(MOD_ROOT, rel))

    # 3. Unity Player.log (exact path logged by the game itself)
    local_low = os.path.join(os.path.expanduser("~"), "AppData", "LocalLow", "mulonggame", "MagicChessGoGo")
    for log_name in ("Player.log", "Player-prev.log"):
        lp = os.path.join(local_low, log_name)
        if os.path.isfile(lp):
            try:
                with open(lp, "r", encoding="utf-8", errors="ignore") as f:
                    head = f.read(32768)
                for m in re.findall(r"([A-Za-z]:[/\\][^\r\n'\"]+MagicChessGoGo_Data)", head):
                    candidates.append(m.replace("/", "\\"))
            except Exception:
                pass

    # 4. Windows Start Menu / Desktop shortcuts (.lnk)
    lnk_dirs = [
        os.path.join(os.environ.get("ProgramData", r"C:\ProgramData"), r"Microsoft\Windows\Start Menu\Programs"),
        os.path.join(os.environ.get("APPDATA", ""), r"Microsoft\Windows\Start Menu\Programs"),
        os.path.join(os.path.expanduser("~"), "Desktop"),
    ]
    for ld in lnk_dirs:
        if not ld or not os.path.isdir(ld):
            continue
        for dp, _, fns in os.walk(ld):
            for fn in fns:
                fl = fn.lower()
                if fl.endswith(".lnk") and ("magic" in fl or "mcgg" in fl or "moonton" in fl):
                    candidates.extend(_extract_paths_from_lnk(os.path.join(dp, fn)))

    # 5. Windows Registry Uninstall / App Paths
    try:
        import winreg
        reg_roots = [
            (winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Uninstall"),
            (winreg.HKEY_LOCAL_MACHINE, r"Software\Microsoft\Windows\CurrentVersion\Uninstall"),
            (winreg.HKEY_LOCAL_MACHINE, r"Software\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall"),
        ]
        for hive, sub in reg_roots:
            try:
                with winreg.OpenKey(hive, sub) as k:
                    i = 0
                    while True:
                        try:
                            sname = winreg.EnumKey(k, i)
                            i += 1
                            with winreg.OpenKey(k, sname) as sk:
                                for vname in ("InstallLocation", "DisplayIcon", "UninstallString"):
                                    try:
                                        val, _ = winreg.QueryValueEx(sk, vname)
                                        if isinstance(val, str) and ("magicchess" in val.lower() or "moonton" in val.lower()):
                                            candidates.append(val)
                                    except OSError:
                                        pass
                        except OSError:
                            break
            except OSError:
                pass
    except Exception:
        pass

    # Evaluate fast candidates first before scanning drives
    for cand in candidates:
        res = _normalize_mcgg_root(cand)
        if res:
            _CACHED_PATHS = res
            GAME_DATA = res["game_data"]
            _save_game_path_cache(res)
            return res

    # 6. Common folders + shallow depth-2 scan across all fixed drives (C:, D:, E:, ...)
    skip_dirs = {
        "windows", "$recycle.bin", "system volume information", "programdata",
        "users", "recovery", "perflogs", "msocache", "intel", "amd", "nvidia",
    }
    common_sub = (
        "MagicChessGoGo",
        "MCGG",
        r"Gim\MCGG\MagicChessGoGo",
        r"Games\MagicChessGoGo",
        r"Games\MCGG",
        r"Game\MagicChessGoGo",
        r"Program Files\MagicChessGoGo",
        r"Program Files (x86)\MagicChessGoGo",
        r"Program Files\Moonton\MagicChessGoGo",
    )
    for drv in _get_fixed_drives():
        for sub in common_sub:
            res = _normalize_mcgg_root(os.path.join(drv, sub))
            if res:
                _CACHED_PATHS = res
                GAME_DATA = res["game_data"]
                _save_game_path_cache(res)
                return res
        try:
            with os.scandir(drv) as it1:
                for e1 in it1:
                    if not e1.is_dir(follow_symlinks=False):
                        continue
                    if e1.name.lower() in skip_dirs or e1.name.startswith("."):
                        continue
                    res = _normalize_mcgg_root(e1.path)
                    if res:
                        _CACHED_PATHS = res
                        GAME_DATA = res["game_data"]
                        _save_game_path_cache(res)
                        return res
                    try:
                        with os.scandir(e1.path) as it2:
                            for e2 in it2:
                                if not e2.is_dir(follow_symlinks=False):
                                    continue
                                res = _normalize_mcgg_root(e2.path)
                                if res:
                                    _CACHED_PATHS = res
                                    GAME_DATA = res["game_data"]
                                    _save_game_path_cache(res)
                                    return res
                    except OSError:
                        pass
        except OSError:
            pass

    return None


def get_game_data() -> str:
    paths = detect_game_paths()
    if paths:
        return paths["game_data"]
    return _DEFAULT_GAME_DATA


def write_mod_root_marker(game_dir: str):
    """Writes mcgg_mod_root.txt next to version.dll so version.dll works from any folder on any PC."""
    if not game_dir or not os.path.isdir(game_dir):
        return
    marker = os.path.join(game_dir, "mcgg_mod_root.txt")
    with open(marker, "w", encoding="utf-8") as f:
        f.write(MOD_ROOT)


def remove_mod_root_marker(game_dir: str):
    if not game_dir:
        return
    marker = os.path.join(game_dir, "mcgg_mod_root.txt")
    if os.path.exists(marker):
        os.remove(marker)


GAME_DATA = get_game_data()


def find_game_bundle(name_or_path: str) -> str:
    if os.path.isfile(name_or_path):
        return name_or_path
    fname = os.path.basename(name_or_path)
    if not fname.lower().endswith(".unity3d"):
        fname += ".unity3d"
    gdata = get_game_data()
    # O(1) fast checks across standard StreamingAssets subdirectories (avoids 42,000-file os.walk!)
    for sub in (
        ("StreamingAssets", "Document", "windows"),
        ("StreamingAssets", "Art", "windows"),
        ("StreamingAssets", "UI", "windows"),
        ("StreamingAssets", "Scenes", "windows"),
        ("StreamingAssets", "windows"),
        ("dragon2017", "assets", "Document", "windows"),
        ("dragon2017", "assets", "Art", "windows"),
    ):
        p = os.path.join(gdata, *sub, fname)
        if os.path.isfile(p):
            return p
    for root in [os.path.join(gdata, "StreamingAssets"), os.path.join(gdata, "dragon2017")]:
        if not os.path.isdir(root):
            continue
        for dp, _, fns in os.walk(root):
            for f in fns:
                if f.lower() == fname.lower():
                    return os.path.join(dp, f)
    raise FileNotFoundError(f"Bundle tidak ditemukan di folder game ({gdata}): {name_or_path}")


def read_unityfs(path: str):
    with open(path, "rb") as f:
        data = f.read()
    pos = 0

    def cstr():
        nonlocal pos
        e = data.index(b"\x00", pos)
        s = data[pos:e].decode("ascii")
        pos = e + 1
        return s

    sig = cstr()
    if sig != "UnityFS":
        raise ValueError(f"Bukan UnityFS valid: {sig}")
    ver = struct.unpack_from(">I", data, pos)[0]
    pos += 4
    u_ver = cstr()
    u_rev = cstr()
    size, comp_sz, uncomp_sz, flags = struct.unpack_from(">QIII", data, pos)
    pos += 20
    if ver >= 7:
        pos = (pos + 15) & ~15

    comp_type = flags & 0x3F
    if flags & 0x80:
        info_bytes = data[len(data) - comp_sz:]
        blocks_start = pos
    else:
        info_bytes = data[pos:pos + comp_sz]
        blocks_start = pos + comp_sz

    if comp_type in (2, 3):
        info = lz4.block.decompress(info_bytes, uncompressed_size=uncomp_sz)
    elif comp_type == 0:
        info = info_bytes
    else:
        raise ValueError(f"Unsupported blocksInfo compression: {comp_type}")

    ipos = 16  # uncompressedDataHash
    num_blocks = struct.unpack_from(">I", info, ipos)[0]
    ipos += 4
    blocks = []
    for _ in range(num_blocks):
        bu, bc, bf = struct.unpack_from(">IIH", info, ipos)
        ipos += 10
        blocks.append((bu, bc, bf))

    num_nodes = struct.unpack_from(">I", info, ipos)[0]
    ipos += 4
    nodes = []
    for _ in range(num_nodes):
        noff, nsz, nflg = struct.unpack_from(">QQI", info, ipos)
        ipos += 20
        ne = info.index(b"\x00", ipos)
        nname = info[ipos:ne].decode("ascii")
        ipos = ne + 1
        nodes.append((noff, nsz, nflg, nname))

    out = bytearray()
    bpos = blocks_start
    for bu, bc, bf in blocks:
        raw = data[bpos:bpos + bc]
        bpos += bc
        ct = bf & 0x3F
        if ct == 0:
            out.extend(raw)
        elif ct == 1:
            d = lzma.LZMADecompressor(
                lzma.FORMAT_RAW,
                filters=[lzma._decode_filter_properties(lzma.FILTER_LZMA1, raw[:5])],
            )
            out.extend(d.decompress(raw[5:], max_length=bu))
        elif ct in (2, 3):
            out.extend(lz4.block.decompress(raw, uncompressed_size=bu))
        else:
            raise ValueError(f"Unsupported block compression: {ct}")

    header = (sig, ver, u_ver, u_rev, flags)
    node_blobs = [(nname, nflg, bytes(out[noff:noff + nsz])) for (noff, nsz, nflg, nname) in nodes]
    return header, node_blobs


def write_unityfs(out_path: str, header, node_blobs):
    sig, ver, u_ver, u_rev, _orig_flags = header
    # Concatenate node blobs and record offsets
    stream = bytearray()
    nodes_meta = []
    for nname, nflg, blob in node_blobs:
        off = len(stream)
        stream.extend(blob)
        nodes_meta.append((off, len(blob), nflg, nname))

    # Compress in 128 KB chunks with LZ4HC (type 3, Unity standard)
    chunk_size = 128 * 1024
    blocks_meta = []
    comp_data = bytearray()
    for off in range(0, len(stream), chunk_size):
        chunk = bytes(stream[off:off + chunk_size])
        c = lz4.block.compress(chunk, mode="high_compression", store_size=False)
        if len(c) < len(chunk):
            blocks_meta.append((len(chunk), len(c), 0x0003))
            comp_data.extend(c)
        else:
            blocks_meta.append((len(chunk), len(chunk), 0x0000))
            comp_data.extend(chunk)

    # Build blocksInfo
    info = bytearray(16)  # 16-byte hash (zeros is valid for UnityFS)
    info.extend(struct.pack(">I", len(blocks_meta)))
    for bu, bc, bf in blocks_meta:
        info.extend(struct.pack(">IIH", bu, bc, bf))
    info.extend(struct.pack(">I", len(nodes_meta)))
    for noff, nsz, nflg, nname in nodes_meta:
        info.extend(struct.pack(">QQI", noff, nsz, nflg))
        info.extend(nname.encode("ascii") + b"\x00")

    uncomp_info_sz = len(info)
    comp_info = lz4.block.compress(bytes(info), mode="high_compression", store_size=False)
    flags = 0x43  # blocksAndDirectoryInfoCombined | LZ4HC blocksInfo at start

    # Build header
    hdr = bytearray()
    hdr.extend(sig.encode("ascii") + b"\x00")
    hdr.extend(struct.pack(">I", ver))
    hdr.extend(u_ver.encode("ascii") + b"\x00")
    hdr.extend(u_rev.encode("ascii") + b"\x00")
    size_pos = len(hdr)
    hdr.extend(struct.pack(">QIII", 0, len(comp_info), uncomp_info_sz, flags))
    if ver >= 7:
        pad = (16 - (len(hdr) % 16)) % 16
        hdr.extend(b"\x00" * pad)

    total_size = len(hdr) + len(comp_info) + len(comp_data)
    struct.pack_into(">Q", hdr, size_pos, total_size)

    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "wb") as f:
        f.write(hdr)
        f.write(comp_info)
        f.write(comp_data)


def parse_serialized_file(cab: bytes):
    meta_sz, file_sz, ver, data_off, endian = struct.unpack_from(">IIIIB", cab, 0)
    if ver < 17 or ver > 22:
        raise ValueError(f"Unsupported SerializedFile version: {ver}")
    pos = 20
    e = "<" if endian == 0 else ">"
    u_ver_end = cab.index(b"\x00", pos)
    pos = u_ver_end + 1
    _platform, has_typetree = struct.unpack_from(e + "iB", cab, pos)
    pos += 5
    type_count = struct.unpack_from(e + "I", cab, pos)[0]
    pos += 4
    types = []
    for _ in range(type_count):
        cid, _stripped, _script_idx = struct.unpack_from(e + "iBh", cab, pos)
        pos += 7
        if cid == 114:
            pos += 16
        pos += 16
        types.append(cid)
        if has_typetree:
            num_nodes, str_buf_sz = struct.unpack_from(e + "II", cab, pos)
            pos += 8
            node_sz = 32 if ver >= 19 else 24
            pos += num_nodes * node_sz + str_buf_sz
            if ver >= 21:
                dep_cnt = struct.unpack_from(e + "I", cab, pos)[0]
                pos += 4 + dep_cnt * 4

    obj_count = struct.unpack_from(e + "I", cab, pos)[0]
    pos += 4
    objs = []
    for _ in range(obj_count):
        pos = (pos + 3) & ~3
        entry_pos = pos
        pid, byte_start, byte_sz, type_idx = struct.unpack_from(e + "qIII", cab, pos)
        pos += 20
        objs.append({
            "entry_pos": entry_pos,
            "pid": pid,
            "byte_start": byte_start,
            "byte_sz": byte_sz,
            "type_idx": type_idx,
            "cid": types[type_idx],
        })
    return {
        "meta_sz": meta_sz,
        "file_sz": file_sz,
        "ver": ver,
        "data_off": data_off,
        "endian": e,
        "objs": objs,
    }


def _read_u_str(buf: bytes, pos: int, e: str):
    ln = struct.unpack_from(e + "I", buf, pos)[0]
    pos += 4
    s = buf[pos:pos + ln].decode("utf-8", "replace")
    pos += ln
    pos = (pos + 3) & ~3
    return s, pos


def _write_u_str(s: str, e: str) -> bytes:
    raw = s.encode("utf-8")
    pad = (4 - (len(raw) % 4)) % 4
    return struct.pack(e + "I", len(raw)) + raw + (b"\x00" * pad)


def read_bundle_identity(bundle_path: str):
    header, node_blobs = read_unityfs(bundle_path)
    cab_name, _, cab = node_blobs[0]
    sf = parse_serialized_file(cab)
    e = sf["endian"]
    data_off = sf["data_off"]

    ab_obj = next((o for o in sf["objs"] if o["cid"] == 142), None)
    if not ab_obj:
        raise ValueError(f"Tidak ada objek AssetBundle (cid=142) di {bundle_path}")

    ab = cab[data_off + ab_obj["byte_start"]: data_off + ab_obj["byte_start"] + ab_obj["byte_sz"]]
    p = 0
    m_name, p = _read_u_str(ab, p, e)
    preload_cnt = struct.unpack_from(e + "I", ab, p)[0]
    p += 4 + preload_cnt * 12
    cont_cnt = struct.unpack_from(e + "I", ab, p)[0]
    p += 4
    containers = []
    for _ in range(cont_cnt):
        k, p = _read_u_str(ab, p, e)
        pidx, pcnt, f_id, p_id = struct.unpack_from(e + "iiIq", ab, p)
        p += 20
        containers.append((k, pidx, pcnt, f_id, p_id))
    p += 24  # m_MainAsset (20) + m_RuntimeCompatibility (4)
    ab_name, p = _read_u_str(ab, p, e)

    go_name = None
    if containers:
        tpid = containers[0][4]
        go_obj = next((o for o in sf["objs"] if o["pid"] == tpid and o["cid"] == 1), None)
        if go_obj:
            go = cab[data_off + go_obj["byte_start"]: data_off + go_obj["byte_start"] + go_obj["byte_sz"]]
            gp = 0
            comp_cnt = struct.unpack_from(e + "I", go, gp)[0]
            gp += 4 + comp_cnt * 12 + 4  # + m_Layer
            go_name, _ = _read_u_str(go, gp, e)

    return {
        "cab_name": cab_name,
        "m_name": m_name,
        "ab_name": ab_name,
        "containers": containers,
        "go_name": go_name,
    }


def _patch_assetbundle_bytes(ab: bytes, e: str, new_m_name: str, new_ab_name: str, new_container_key: str):
    p = 0
    _, p = _read_u_str(ab, p, e)
    preload_start = p
    preload_cnt = struct.unpack_from(e + "I", ab, p)[0]
    p += 4 + preload_cnt * 12
    preload_bytes = ab[preload_start:p]

    cont_cnt = struct.unpack_from(e + "I", ab, p)[0]
    p += 4
    new_cont = bytearray(struct.pack(e + "I", cont_cnt))
    first_pid = None
    for idx in range(cont_cnt):
        old_k, p = _read_u_str(ab, p, e)
        ainfo = ab[p:p + 20]
        pidx, pcnt, f_id, p_id = struct.unpack_from(e + "iiIq", ainfo, 0)
        p += 20
        if idx == 0:
            first_pid = p_id
            k_to_write = new_container_key
        else:
            k_to_write = old_k
        new_cont.extend(_write_u_str(k_to_write, e))
        new_cont.extend(ainfo)

    mid_bytes = ab[p:p + 24]  # m_MainAsset (20) + m_RuntimeCompatibility (4)
    p += 24
    _, p = _read_u_str(ab, p, e)
    tail_bytes = ab[p:]

    rebuilt = (
        _write_u_str(new_m_name, e)
        + preload_bytes
        + bytes(new_cont)
        + mid_bytes
        + _write_u_str(new_ab_name, e)
        + tail_bytes
    )
    return rebuilt, first_pid


def _patch_gameobject_name(go: bytes, e: str, new_go_name: str) -> bytes:
    gp = 0
    comp_cnt = struct.unpack_from(e + "I", go, gp)[0]
    prefix_end = 4 + comp_cnt * 12 + 4  # components + m_Layer
    prefix = go[:prefix_end]
    _, after_name = _read_u_str(go, prefix_end, e)
    suffix = go[after_name:]
    return prefix + _write_u_str(new_go_name, e) + suffix


def repack_skin_swap(source_bundle: str, target_bundle: str, out_dir: str = BUNDLES_OUT_DIR) -> str:
    """
    Repacks `target_bundle` (skin yang diinginkan) agar menyamar 100% sebagai
    `source_bundle` (skin default yang sedang dipakai), lalu menyimpannya ke
    `out_dir/<source_filename>.unity3d`.
    """
    src_path = find_game_bundle(source_bundle)
    dst_path = find_game_bundle(target_bundle)
    src_filename = os.path.basename(src_path)

    src_id = read_bundle_identity(src_path)
    if not src_id["containers"]:
        raise ValueError(f"Bundle sumber tidak punya m_Container: {src_filename}")

    header, node_blobs = read_unityfs(dst_path)
    dst_cab_name, dst_cab_flags, dst_cab = node_blobs[0]
    sf = parse_serialized_file(dst_cab)
    e = sf["endian"]
    data_off = sf["data_off"]

    # 1. Extract every object blob and patch AssetBundle (cid=142) + root GameObject (cid=1)
    ab_obj = next((o for o in sf["objs"] if o["cid"] == 142), None)
    if not ab_obj:
        raise ValueError(f"Bundle pengganti tidak punya AssetBundle (cid=142): {target_bundle}")

    ab_raw = dst_cab[data_off + ab_obj["byte_start"]: data_off + ab_obj["byte_start"] + ab_obj["byte_sz"]]
    new_ab_raw, root_pid = _patch_assetbundle_bytes(
        ab_raw, e, src_id["m_name"], src_id["ab_name"], src_id["containers"][0][0]
    )

    patched_blobs = {}
    patched_blobs[ab_obj["pid"]] = new_ab_raw

    if root_pid is not None and src_id["go_name"]:
        go_obj = next((o for o in sf["objs"] if o["pid"] == root_pid and o["cid"] == 1), None)
        if go_obj:
            go_raw = dst_cab[data_off + go_obj["byte_start"]: data_off + go_obj["byte_start"] + go_obj["byte_sz"]]
            patched_blobs[go_obj["pid"]] = _patch_gameobject_name(go_raw, e, src_id["go_name"])

    # 2. Rebuild SerializedFile preserving header metadata and 8-byte object alignment
    new_hdr = bytearray(dst_cab[:data_off])
    new_data = bytearray()

    for o in sf["objs"]:
        # Align each object start to 8 bytes (Unity standard)
        pad = (8 - (len(new_data) % 8)) % 8
        if pad:
            new_data.extend(b"\x00" * pad)
        new_start = len(new_data)
        blob = patched_blobs.get(
            o["pid"],
            dst_cab[data_off + o["byte_start"]: data_off + o["byte_start"] + o["byte_sz"]],
        )
        new_data.extend(blob)
        # Update (byte_start, byte_sz) in object table entry (pid is 8 bytes at entry_pos)
        struct.pack_into(e + "II", new_hdr, o["entry_pos"] + 8, new_start, len(blob))

    new_file_sz = data_off + len(new_data)
    struct.pack_into(">I", new_hdr, 4, new_file_sz)
    new_cab = bytes(new_hdr + new_data)

    # 3. Rename CAB in-place (exact same 36-byte length: "CAB-" + 32 hex chars) to match source CAB
    src_cab_name = src_id["cab_name"]
    if len(src_cab_name) == len(dst_cab_name) and dst_cab_name.startswith("CAB-") and src_cab_name.startswith("CAB-"):
        new_cab = new_cab.replace(dst_cab_name.encode("ascii"), src_cab_name.encode("ascii"))
        new_cab = new_cab.replace(dst_cab_name.lower().encode("ascii"), src_cab_name.lower().encode("ascii"))
        new_nodes = [(src_cab_name, dst_cab_flags, new_cab)]
        for nname, nflg, nblob in node_blobs[1:]:
            renamed = nname.replace(dst_cab_name, src_cab_name)
            new_nodes.append((renamed, nflg, nblob))
    else:
        new_nodes = [(dst_cab_name, dst_cab_flags, new_cab)] + node_blobs[1:]

    out_path = os.path.join(out_dir, src_filename)
    write_unityfs(out_path, header, new_nodes)
    return out_path


if __name__ == "__main__":
    import sys
    if len(sys.argv) >= 2 and sys.argv[1] == "--bat-env":
        paths = detect_game_paths()
        if not paths:
            sys.exit(1)
        print(f"GAME_DIR={paths['game_dir']}")
        print(f"LAUNCHER_DIR={paths['launcher_dir']}")
        print(f"LAUNCHER_EXE={paths['launcher_exe']}")
        print(f"GAME_DATA={paths['game_data']}")
        sys.exit(0)
    if len(sys.argv) < 3:
        print("Usage: py -3 bundle_repacker.py <source_default.unity3d> <target_skin.unity3d>")
        sys.exit(1)
    out = repack_skin_swap(sys.argv[1], sys.argv[2])
    ident = read_bundle_identity(out)
    print(f"[OK] Repack selesai: {out}")
    print(f"     CAB      : {ident['cab_name']}")
    print(f"     Container: {ident['containers'][0][0] if ident['containers'] else '-'}")
    print(f"     Root GO  : {ident['go_name']}")
