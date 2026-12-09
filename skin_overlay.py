r"""
MCGG PC Floating Skin Overlay (Stable, Non-Blocking, Always-on-Top)
Fixes for 100% responsiveness:
- O(1) bundle lookup (no 42,000-file disk scan on UI thread)
- Async startup loading
- exportselection=False + _updating_ui lock (zero recursive ListboxSelect loops)
- Inline colored status bar (zero hidden modal messageboxes behind -topmost window)
"""

import os
import shutil
import subprocess
import threading
from collections import defaultdict
import tkinter as tk
from tkinter import filedialog

import bundle_repacker as br
import full_skin_swapper as fss

MOD_ROOT = os.path.dirname(os.path.abspath(__file__))
MASTER_DLL = os.path.join(MOD_ROOT, "bin", "version.dll")
GAME_DIR = ""
GAME_DLL = ""
LAUNCHER_EXE = ""


def _refresh_game_paths():
    global GAME_DIR, GAME_DLL, LAUNCHER_EXE
    paths = br.detect_game_paths()
    if paths:
        GAME_DIR = paths["game_dir"]
        GAME_DLL = os.path.join(GAME_DIR, "version.dll")
        LAUNCHER_EXE = paths["launcher_exe"]
        return True
    return False


_refresh_game_paths()

HERO_DISPLAY_NAMES = {
    4501: "Alucard",
    4504: "Franco",
    4505: "Lancelot",
    4506: "Odette",
    4507: "Akai",
    4510: "Alice",
    4511: "Julian",
    4512: "Harley",
    4514: "Popol & Kupa",
    4515: "Yu Zhong",
    4516: "Luo Yi",
    4517: "Vexana",
    4518: "Ruby",
    4519: "Minotaur",
    4520: "Kagura",
    4521: "Johnson",
    4522: "Lunox",
    4523: "Lylia",
    4524: "Aamon",
    4525: "Chang'e",
    4526: "Novaria",
    4701: "Chou",
    4702: "Wanwan",
    4703: "Nana",
    4704: "Ling",
    4705: "Layla",
    4706: "Vale",
    4707: "Zilong",
    4708: "Fanny",
    4709: "Angela",
    4711: "Moskov",
    4712: "Guinevere",
    4713: "Lukas",
    4714: "Miya",
    4715: "Aurora",
    4716: "Karina",
    4717: "Valir",
    4718: "Dyrroth",
    4719: "Paquito",
    4720: "Gusion",
    4721: "Suyou",
    4723: "Freya",
    4725: "Brody",
    4726: "Hayabusa",
}

BG_MAIN = "#12151E"
BG_CARD = "#1B2030"
BG_HOVER = "#262E45"
ACCENT = "#38BDF8"
ACCENT_GREEN = "#22C55E"
ACCENT_RED = "#EF4444"
ACCENT_GOLD = "#F59E0B"
FG_TEXT = "#F1F5F9"
FG_DIM = "#94A3B8"


class FloatingSkinOverlay(tk.Tk):
    def __init__(self):
        super().__init__()
        self.overrideredirect(True)
        self.attributes("-topmost", True)
        self.configure(bg=BG_MAIN)

        self.expanded = True
        self.drag_x = 0
        self.drag_y = 0
        self.drag_moved = False
        self._updating_ui = False
        self._is_applying = False

        self.mod_enabled = bool(GAME_DLL and os.path.exists(GAME_DLL))
        self.active_mode = "commander"
        self.commanders = []
        self._visible_commanders = []
        self._current_cmd = None
        self.selected_hero_id = None
        self.pending_swaps = {}

        self.chessboards = []
        self._visible_boards = []
        self.board_tier_filter = None  # None = all, or int grade 1..6
        self.pending_chessboard = None  # None = Default (1900011), else int skin_id

        self.search_var = tk.StringVar()
        self.board_search_var = tk.StringVar()
        self.status_var = tk.StringVar(value="Memuat daftar Commander & Chessboard...")

        self._build_widgets()
        self._position_initial()
        self._update_toggle_visual()

        if not GAME_DIR:
            self.after(150, self._prompt_game_folder)
        else:
            # Load commander data asynchronously so window opens instantaneously
            threading.Thread(target=self._load_data_async, daemon=True).start()

    def _prompt_game_folder(self):
        self._set_status("Lokasi MCGG belum ditemukan otomatis. Pilih folder instalasi MCGG...", ACCENT_GOLD)
        picked = filedialog.askdirectory(
            parent=self,
            title="Pilih folder instalasi Magic Chess: Go Go (yang berisi MagicChessGoGo.exe atau moontonmcgglauncher.exe)",
        )
        if picked and br.set_game_root(picked):
            _refresh_game_paths()
            self.mod_enabled = bool(GAME_DLL and os.path.exists(GAME_DLL))
            self._update_toggle_visual()
            self._set_status(f"Game ditemukan: {GAME_DIR}. Memuat daftar skin...", ACCENT)
            threading.Thread(target=self._load_data_async, daemon=True).start()
        else:
            self._set_status("Folder game MCGG belum dipilih. Tutup lalu buka ulang overlay untuk memilih.", ACCENT_RED)

    def _set_status(self, msg: str, color: str = FG_DIM):
        self.status_var.set(msg)
        if hasattr(self, "status_lbl"):
            self.status_lbl.config(fg=color)

    def _load_data_async(self):
        try:
            all_skins = fss.list_commander_skins()
            by_hero = defaultdict(list)
            for s in all_skins:
                hid = s["hero_id"]
                if hid in (505, 4798, 4799, 47191):
                    continue
                by_hero[hid].append(s)

            loaded = []
            for hid, lst in sorted(by_hero.items()):
                if len(lst) < 2:
                    continue
                # Sort by true in-game rarity tier (Default first, highest tier at bottom!)
                lst.sort(key=lambda x: x.get("rank_tuple", (0, 0, 0, 0, 0, x["skin_id"])))
                def_skin = next((x for x in lst if x.get("is_default")), None)
                if def_skin is None:
                    def_skin = next((x for x in lst if x["skin_id"] == hid * 10 + 1), lst[0])
                raw_model = def_skin["model"].replace("hero_qishou_", "").split("_")[0].capitalize()
                name = HERO_DISPLAY_NAMES.get(hid, raw_model)
                loaded.append({
                    "hero_id": hid,
                    "name": name,
                    "default_id": def_skin["skin_id"],
                    "skins": lst,
                })
            loaded.sort(key=lambda c: c["name"].lower())
            saved = fss.load_saved_swaps()
            boards = fss.list_chessboard_skins()
            saved_board = fss.load_chessboard_swap()
            self.after(0, lambda: self._on_data_loaded(loaded, saved, boards, saved_board, None))
        except Exception as ex:
            self.after(0, lambda: self._on_data_loaded([], {}, [], None, str(ex)))

    def _on_data_loaded(self, loaded, saved, boards, saved_board, err):
        if err:
            self._set_status(f"Error baca config: {err}", ACCENT_RED)
            return
        self.commanders = loaded
        self.pending_swaps = saved
        self.chessboards = boards
        self.pending_chessboard = saved_board
        self.lbl_title.config(text=f"  MCGG PC Floating Skin Overlay  ({len(loaded)} Commander | {len(boards)} Chessboard)")
        self.mode_cmd_btn.config(text=f"Commander ({len(loaded)})")
        self.mode_board_btn.config(text=f"Chessboard ({len(boards)})")
        self._render_commander_list()
        self._render_board_list()
        board_name = next((b["name"] for b in boards if b["skin_id"] == saved_board), None)
        board_msg = f"Map={board_name}" if board_name else "Map=Origin Remains (Default)"
        self._set_status(f"Siap — {len(loaded)} Commander ({len(saved)} aktif) | {len(boards)} Map ({board_msg}).", ACCENT_GREEN)

    def _position_initial(self):
        sw = self.winfo_screenwidth()
        w, h = 680, 500
        x = max(20, sw - w - 30)
        y = 70
        self.geometry(f"{w}x{h}+{x}+{y}")

    def _start_drag(self, event):
        self.drag_x = event.x_root - self.winfo_x()
        self.drag_y = event.y_root - self.winfo_y()
        self.drag_moved = False

    def _do_drag(self, event):
        nx = event.x_root - self.drag_x
        ny = event.y_root - self.drag_y
        if abs(nx - self.winfo_x()) > 2 or abs(ny - self.winfo_y()) > 2:
            self.drag_moved = True
        self.geometry(f"+{nx}+{ny}")

    def _build_widgets(self):
        # --- MINI BUBBLE VIEW ---
        self.bubble_frame = tk.Frame(self, bg=BG_CARD, highlightbackground=ACCENT, highlightthickness=2)
        self.bubble_btn = tk.Label(
            self.bubble_frame,
            text=" ● MCGG SKIN ",
            bg=BG_CARD,
            fg=FG_TEXT,
            font=("Segoe UI", 10, "bold"),
            padx=8,
            pady=6,
            cursor="hand2",
        )
        self.bubble_btn.pack(fill="both", expand=True)
        self.bubble_btn.bind("<Button-1>", self._start_drag)
        self.bubble_btn.bind("<B1-Motion>", self._do_drag)
        self.bubble_btn.bind("<ButtonRelease-1>", self._on_bubble_click)

        # --- EXPANDED PANEL VIEW ---
        self.panel_frame = tk.Frame(self, bg=BG_MAIN, highlightbackground=ACCENT, highlightthickness=1)
        self.panel_frame.pack(fill="both", expand=True)

        # Titlebar
        titlebar = tk.Frame(self.panel_frame, bg=BG_CARD, height=38)
        titlebar.pack(fill="x")
        titlebar.bind("<Button-1>", self._start_drag)
        titlebar.bind("<B1-Motion>", self._do_drag)

        self.lbl_title = tk.Label(
            titlebar,
            text="  MCGG PC Floating Skin Overlay",
            bg=BG_CARD,
            fg=ACCENT,
            font=("Segoe UI", 10, "bold"),
        )
        self.lbl_title.pack(side="left", pady=7)
        self.lbl_title.bind("<Button-1>", self._start_drag)
        self.lbl_title.bind("<B1-Motion>", self._do_drag)

        tk.Button(
            titlebar, text="✕", command=self.destroy,
            bg=BG_CARD, fg=FG_DIM, activebackground=ACCENT_RED, activeforeground="white",
            bd=0, font=("Segoe UI", 10, "bold"), padx=10, cursor="hand2"
        ).pack(side="right", fill="y")

        tk.Button(
            titlebar, text="— Mini", command=self.collapse_to_bubble,
            bg=BG_CARD, fg=FG_TEXT, activebackground=BG_HOVER, activeforeground=ACCENT,
            bd=0, font=("Segoe UI", 9, "bold"), padx=10, cursor="hand2"
        ).pack(side="right", fill="y")

        # Master Toggle + Quick All-Hero Bar
        ctrl = tk.Frame(self.panel_frame, bg=BG_MAIN, padx=10, pady=8)
        ctrl.pack(fill="x")

        self.toggle_btn = tk.Button(
            ctrl,
            text="AKTIFKAN SKIN MOD: ON",
            command=self.toggle_master_mod,
            bg=ACCENT_GREEN,
            fg="#052E16",
            activebackground="#16A34A",
            bd=0,
            font=("Segoe UI", 10, "bold"),
            padx=14,
            pady=6,
            cursor="hand2",
        )
        self.toggle_btn.pack(side="left")

        tk.Button(
            ctrl,
            text="★ Semua Hero -> Skin Tertinggi",
            command=self.select_top_skin_all,
            bg=ACCENT_GOLD,
            fg="#1C1917",
            activebackground="#D97706",
            bd=0,
            font=("Segoe UI", 9, "bold"),
            padx=10,
            pady=6,
            cursor="hand2",
        ).pack(side="left", padx=(8, 4))

        tk.Button(
            ctrl,
            text="Reset Semua",
            command=self.reset_all_selections,
            bg=BG_HOVER,
            fg=FG_TEXT,
            activebackground="#334155",
            bd=0,
            font=("Segoe UI", 9),
            padx=10,
            pady=6,
            cursor="hand2",
        ).pack(side="left", padx=4)

        # Mode Switcher Row (Commander vs Chessboard)
        modebar = tk.Frame(self.panel_frame, bg=BG_MAIN, padx=10)
        modebar.pack(fill="x", pady=(0, 6))

        self.mode_cmd_btn = tk.Button(
            modebar,
            text="Commander",
            command=lambda: self.switch_mode("commander"),
            bg=ACCENT,
            fg="#082F49",
            activebackground=ACCENT,
            bd=0,
            font=("Segoe UI", 9, "bold"),
            padx=14,
            pady=4,
            cursor="hand2",
        )
        self.mode_cmd_btn.pack(side="left")

        self.mode_board_btn = tk.Button(
            modebar,
            text="Chessboard",
            command=lambda: self.switch_mode("chessboard"),
            bg=BG_CARD,
            fg=FG_DIM,
            activebackground=BG_HOVER,
            bd=0,
            font=("Segoe UI", 9, "bold"),
            padx=14,
            pady=4,
            cursor="hand2",
        )
        self.mode_board_btn.pack(side="left", padx=(6, 0))

        # Main Container holding active mode view
        self.mode_container = tk.Frame(self.panel_frame, bg=BG_MAIN, padx=10)
        self.mode_container.pack(fill="both", expand=True)

        # --- VIEW 1: Commander Split Area ---
        self.cmd_body = tk.Frame(self.mode_container, bg=BG_MAIN)
        self.cmd_body.pack(fill="both", expand=True)

        # Left column
        left = tk.Frame(self.cmd_body, bg=BG_CARD, width=240)
        left.pack(side="left", fill="both", expand=False, padx=(0, 8))
        left.pack_propagate(False)

        srow = tk.Frame(left, bg=BG_CARD, padx=6, pady=6)
        srow.pack(fill="x")
        tk.Label(srow, text="Cari Hero:", bg=BG_CARD, fg=FG_DIM, font=("Segoe UI", 9)).pack(side="left")
        se = tk.Entry(
            srow, textvariable=self.search_var, bg=BG_MAIN, fg=FG_TEXT,
            insertbackground=FG_TEXT, bd=0, font=("Segoe UI", 9)
        )
        se.pack(side="left", fill="x", expand=True, padx=(6, 0), ipady=3)
        se.bind("<KeyRelease>", lambda e: self._render_commander_list())

        lwrap = tk.Frame(left, bg=BG_CARD)
        lwrap.pack(fill="both", expand=True, padx=4, pady=(0, 6))
        self.hero_list = tk.Listbox(
            lwrap, bg=BG_MAIN, fg=FG_TEXT, selectbackground=ACCENT, selectforeground="#082F49",
            bd=0, highlightthickness=0, font=("Segoe UI", 10), activestyle="none",
            exportselection=False,
        )
        lscroll = tk.Scrollbar(lwrap, command=self.hero_list.yview)
        self.hero_list.configure(yscrollcommand=lscroll.set)
        self.hero_list.pack(side="left", fill="both", expand=True)
        lscroll.pack(side="right", fill="y")
        self.hero_list.bind("<<ListboxSelect>>", self._on_hero_select)

        # Right column
        right = tk.Frame(self.cmd_body, bg=BG_CARD)
        right.pack(side="left", fill="both", expand=True)

        self.right_header = tk.Label(
            right,
            text="Pilih Commander di kiri untuk memilih skin",
            bg=BG_CARD,
            fg=ACCENT,
            font=("Segoe UI", 10, "bold"),
            anchor="w",
            padx=10,
            pady=8,
        )
        self.right_header.pack(fill="x")

        rwrap = tk.Frame(right, bg=BG_CARD)
        rwrap.pack(fill="both", expand=True, padx=6, pady=(0, 6))
        self.skin_list = tk.Listbox(
            rwrap, bg=BG_MAIN, fg=FG_TEXT, selectbackground=ACCENT_GREEN, selectforeground="#052E16",
            bd=0, highlightthickness=0, font=("Consolas", 10), activestyle="none",
            exportselection=False,
        )
        rscroll = tk.Scrollbar(rwrap, command=self.skin_list.yview)
        self.skin_list.configure(yscrollcommand=rscroll.set)
        self.skin_list.pack(side="left", fill="both", expand=True)
        rscroll.pack(side="right", fill="y")
        self.skin_list.bind("<<ListboxSelect>>", self._on_skin_pick)

        # --- VIEW 2: Chessboard (Map) Area ---
        self.board_body = tk.Frame(self.mode_container, bg=BG_CARD)

        b_top = tk.Frame(self.board_body, bg=BG_CARD, padx=8, pady=8)
        b_top.pack(fill="x")

        self.board_filter_btns = {}
        tier_filters = [
            (None, "Semua"),
            (6, "G6 Legend/Exorcist"),
            (5, "G5 Magical/KOF"),
            (4, "G4 Collector"),
            (3, "G3 Epic"),
            (2, "G2 Special"),
            (1, "G1 Elite/Pass"),
        ]
        frow1 = tk.Frame(b_top, bg=BG_CARD)
        frow1.pack(fill="x", pady=(0, 6))
        for gval, glabel in tier_filters:
            btn = tk.Button(
                frow1,
                text=glabel,
                command=lambda g=gval: self._set_board_filter(g),
                bg=ACCENT if gval is None else BG_HOVER,
                fg="#082F49" if gval is None else FG_TEXT,
                bd=0,
                font=("Segoe UI", 8, "bold"),
                padx=7,
                pady=4,
                cursor="hand2",
            )
            btn.pack(side="left", padx=(0, 4))
            self.board_filter_btns[gval] = btn

        frow2 = tk.Frame(b_top, bg=BG_CARD)
        frow2.pack(fill="x", pady=(0, 6))
        self.board_header = tk.Label(
            frow2,
            text="Chessboard Aktif: Origin Remains (Default)",
            bg=BG_CARD,
            fg=ACCENT,
            font=("Segoe UI", 9, "bold"),
        )
        self.board_header.pack(side="left")

        tk.Button(
            frow2,
            text="Reset Board",
            command=self.reset_board_selection,
            bg=BG_HOVER,
            fg=FG_TEXT,
            activebackground="#334155",
            bd=0,
            font=("Segoe UI", 8),
            padx=8,
            pady=4,
            cursor="hand2",
        ).pack(side="right")

        tk.Button(
            frow2,
            text="★ Chessboard Tertinggi (LEGEND)",
            command=self.select_top_board,
            bg=ACCENT_GOLD,
            fg="#1C1917",
            activebackground="#D97706",
            bd=0,
            font=("Segoe UI", 8, "bold"),
            padx=10,
            pady=4,
            cursor="hand2",
        ).pack(side="right", padx=(0, 6))

        frow3 = tk.Frame(b_top, bg=BG_CARD)
        frow3.pack(fill="x")
        tk.Label(frow3, text="Cari Map:", bg=BG_CARD, fg=FG_DIM, font=("Segoe UI", 9)).pack(side="left")
        be = tk.Entry(
            frow3, textvariable=self.board_search_var, bg=BG_MAIN, fg=FG_TEXT,
            insertbackground=FG_TEXT, bd=0, font=("Segoe UI", 9)
        )
        be.pack(side="left", fill="x", expand=True, padx=(6, 0), ipady=3)
        be.bind("<KeyRelease>", lambda e: self._render_board_list())

        bwrap = tk.Frame(self.board_body, bg=BG_CARD)
        bwrap.pack(fill="both", expand=True, padx=8, pady=(0, 8))
        self.board_list = tk.Listbox(
            bwrap, bg=BG_MAIN, fg=FG_TEXT, selectbackground=ACCENT_GREEN, selectforeground="#052E16",
            bd=0, highlightthickness=0, font=("Consolas", 10), activestyle="none",
            exportselection=False,
        )
        bscroll = tk.Scrollbar(bwrap, command=self.board_list.yview)
        self.board_list.configure(yscrollcommand=bscroll.set)
        self.board_list.pack(side="left", fill="both", expand=True)
        bscroll.pack(side="right", fill="y")
        self.board_list.bind("<<ListboxSelect>>", self._on_board_pick)

        # Bottom action bar
        footer = tk.Frame(self.panel_frame, bg=BG_MAIN, padx=10, pady=8)
        footer.pack(fill="x")

        self.apply_btn = tk.Button(
            footer,
            text="Simpan & Terapkan Skin",
            command=self.apply_changes,
            bg=ACCENT,
            fg="#082F49",
            activebackground="#0284C7",
            bd=0,
            font=("Segoe UI", 10, "bold"),
            padx=16,
            pady=6,
            cursor="hand2",
        )
        self.apply_btn.pack(side="left")

        tk.Button(
            footer,
            text="Buka Launcher Game",
            command=self.launch_game,
            bg=BG_HOVER,
            fg=FG_TEXT,
            activebackground="#334155",
            bd=0,
            font=("Segoe UI", 9, "bold"),
            padx=12,
            pady=6,
            cursor="hand2",
        ).pack(side="left", padx=8)

        tk.Label(
            footer,
            text="Restart game setelah Terapkan agar skin aktif",
            bg=BG_MAIN,
            fg=FG_DIM,
            font=("Segoe UI", 8),
        ).pack(side="right")

        # Inline Status Bar (no modal popups!)
        self.status_lbl = tk.Label(
            self.panel_frame,
            textvariable=self.status_var,
            bg="#0B0E14",
            fg=FG_DIM,
            font=("Segoe UI", 9),
            anchor="w",
            padx=10,
            pady=5,
        )
        self.status_lbl.pack(fill="x")

    # --- Collapse / Expand ---
    def collapse_to_bubble(self):
        self.expanded = False
        self.panel_frame.pack_forget()
        self.bubble_frame.pack(fill="both", expand=True)
        x, y = self.winfo_x(), self.winfo_y()
        self.geometry(f"132x36+{x}+{y}")

    def expand_from_bubble(self):
        self.expanded = True
        self.bubble_frame.pack_forget()
        self.panel_frame.pack(fill="both", expand=True)
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        w, h = 680, 500
        x = min(max(10, self.winfo_x()), sw - w - 10)
        y = min(max(10, self.winfo_y()), sh - h - 40)
        self.geometry(f"{w}x{h}+{x}+{y}")

    def _on_bubble_click(self, _event):
        if not self.drag_moved:
            self.expand_from_bubble()

    # --- Commander & Skin Selection (Re-entrancy Safe!) ---
    def _filtered_commanders(self):
        kw = self.search_var.get().strip().lower()
        if not kw:
            return self.commanders
        return [c for c in self.commanders if kw in c["name"].lower() or kw in str(c["hero_id"])]

    def _render_commander_list(self):
        self._updating_ui = True
        try:
            yview = self.hero_list.yview()
            self.hero_list.delete(0, "end")
            self._visible_commanders = self._filtered_commanders()
            sel_idx = None
            for idx, c in enumerate(self._visible_commanders):
                is_modded = c["default_id"] in self.pending_swaps
                star = "★ " if is_modded else "   "
                self.hero_list.insert("end", f"{star}{c['name']} ({len(c['skins'])} skin)")
                if is_modded:
                    self.hero_list.itemconfig(idx, fg=ACCENT_GOLD)
                if c["hero_id"] == self.selected_hero_id:
                    sel_idx = idx
            if sel_idx is not None:
                self.hero_list.selection_set(sel_idx)
            if yview:
                self.hero_list.yview_moveto(yview[0])
        finally:
            self._updating_ui = False

    def _on_hero_select(self, _event):
        if self._updating_ui:
            return
        sel = self.hero_list.curselection()
        if not sel or sel[0] >= len(self._visible_commanders):
            return
        cmd = self._visible_commanders[sel[0]]
        self.selected_hero_id = cmd["hero_id"]
        self._render_skins_for_commander(cmd)

    def _render_skins_for_commander(self, cmd):
        self._updating_ui = True
        try:
            self.skin_list.delete(0, "end")
            cur_dst = self.pending_swaps.get(cmd["default_id"], cmd["default_id"])
            self.right_header.config(text=f"{cmd['name']}  (Default ID: {cmd['default_id']}) — Pilih Skin:")
            self._current_cmd = cmd
            active_idx = 0
            for idx, s in enumerate(cmd["skins"]):
                is_cur = s["skin_id"] == cur_dst
                prefix = "✔ " if is_cur else "   "
                self.skin_list.insert("end", f"{prefix}{s['label']}")
                tscore = s.get("tier_score", 0)
                if tscore >= 100:
                    self.skin_list.itemconfig(idx, fg=ACCENT_GOLD)
                elif tscore >= 80:
                    self.skin_list.itemconfig(idx, fg=ACCENT)
                if is_cur:
                    active_idx = idx
            self.skin_list.selection_set(active_idx)
        finally:
            self._updating_ui = False

    def _on_skin_pick(self, _event):
        if self._updating_ui or self._current_cmd is None:
            return
        sel = self.skin_list.curselection()
        if not sel or sel[0] >= len(self._current_cmd["skins"]):
            return
        cmd = self._current_cmd
        picked = cmd["skins"][sel[0]]
        if picked["skin_id"] == cmd["default_id"]:
            self.pending_swaps.pop(cmd["default_id"], None)
            self._set_status(f"{cmd['name']} -> Default (asli). Klik 'Simpan & Terapkan Skin'.", FG_DIM)
        else:
            self.pending_swaps[cmd["default_id"]] = picked["skin_id"]
            self._set_status(f"{cmd['name']} -> {picked['label']} (klik 'Simpan & Terapkan Skin').", ACCENT_GOLD)
        self._render_commander_list()
        self._render_skins_for_commander(cmd)

    def select_top_skin_all(self):
        for cmd in self.commanders:
            top_skin = cmd["skins"][-1]
            if top_skin["skin_id"] != cmd["default_id"]:
                self.pending_swaps[cmd["default_id"]] = top_skin["skin_id"]
        self._render_commander_list()
        if self._current_cmd is not None:
            self._render_skins_for_commander(self._current_cmd)
        self._set_status(
            f"Semua {len(self.pending_swaps)} Commander diset ke skin tertinggi! Klik 'Simpan & Terapkan Skin'.",
            ACCENT_GOLD,
        )

    def reset_all_selections(self):
        self.pending_swaps.clear()
        self.pending_chessboard = None
        self._render_commander_list()
        if self._current_cmd is not None:
            self._render_skins_for_commander(self._current_cmd)
        self._render_board_list()
        self._set_status("Semua Commander & Chessboard direset ke Default. Klik 'Simpan & Terapkan Skin'.", FG_DIM)

    # --- Mode Switch & Chessboard Selection ---
    def switch_mode(self, mode: str):
        if mode == self.active_mode:
            return
        self.active_mode = mode
        if mode == "commander":
            self.board_body.pack_forget()
            self.cmd_body.pack(fill="both", expand=True)
            self.mode_cmd_btn.config(bg=ACCENT, fg="#082F49")
            self.mode_board_btn.config(bg=BG_CARD, fg=FG_DIM)
        else:
            self.cmd_body.pack_forget()
            self.board_body.pack(fill="both", expand=True)
            self.mode_board_btn.config(bg=ACCENT, fg="#082F49")
            self.mode_cmd_btn.config(bg=BG_CARD, fg=FG_DIM)

    def _set_board_filter(self, grade):
        self.board_tier_filter = grade
        for gval, btn in self.board_filter_btns.items():
            if gval == grade:
                btn.config(bg=ACCENT, fg="#082F49")
            else:
                btn.config(bg=BG_HOVER, fg=FG_TEXT)
        self._render_board_list()

    def _render_board_list(self):
        if not hasattr(self, "board_list"):
            return
        self._updating_ui = True
        try:
            yview = self.board_list.yview()
            self.board_list.delete(0, "end")
            kw = self.board_search_var.get().strip().lower()
            self._visible_boards = [
                b for b in self.chessboards
                if (self.board_tier_filter is None or b["grade"] == self.board_tier_filter)
                and (
                    not kw
                    or kw in b["name"].lower()
                    or kw in b["tier_name"].lower()
                    or kw in str(b["skin_id"])
                    or kw in b["map_bundle"].lower()
                )
            ]

            cur_id = self.pending_chessboard if self.pending_chessboard is not None else fss.DEFAULT_CHESSBOARD_ID
            sel_idx = None
            for idx, b in enumerate(self._visible_boards):
                is_cur = b["skin_id"] == cur_id
                prefix = "✔ " if is_cur else "   "
                self.board_list.insert("end", f"{prefix}{b['label']}")
                if b["grade"] >= 6:
                    self.board_list.itemconfig(idx, fg=ACCENT_GOLD)
                elif b["grade"] == 5:
                    self.board_list.itemconfig(idx, fg=ACCENT)
                if is_cur:
                    sel_idx = idx
            if sel_idx is not None:
                self.board_list.selection_set(sel_idx)
            if yview:
                self.board_list.yview_moveto(yview[0])
            cur_lbl = next((b["label"] for b in self.chessboards if b["skin_id"] == cur_id), "Default (1900011)")
            self.board_header.config(text=f"Chessboard Aktif: {cur_lbl}")
        finally:
            self._updating_ui = False

    def _on_board_pick(self, _event):
        if self._updating_ui:
            return
        sel = self.board_list.curselection()
        if not sel or sel[0] >= len(self._visible_boards):
            return
        picked = self._visible_boards[sel[0]]
        if picked["is_default"]:
            self.pending_chessboard = None
            self._set_status("Chessboard -> Default (asli). Klik 'Simpan & Terapkan Skin'.", FG_DIM)
        else:
            self.pending_chessboard = picked["skin_id"]
            self._set_status(f"Chessboard -> {picked['label']} (klik 'Simpan & Terapkan Skin').", ACCENT_GOLD)
        self._render_board_list()

    def select_top_board(self):
        if not self.chessboards:
            return
        top_b = self.chessboards[-1]
        self.pending_chessboard = top_b["skin_id"]
        self._render_board_list()
        self._set_status(f"Chessboard diset ke tertinggi: {top_b['label']}! Klik 'Simpan & Terapkan Skin'.", ACCENT_GOLD)

    def reset_board_selection(self):
        self.pending_chessboard = None
        self._render_board_list()
        self._set_status("Chessboard direset ke Default. Klik 'Simpan & Terapkan Skin'.", FG_DIM)

    # --- Master Toggle & Apply ---
    def _update_toggle_visual(self):
        if self.mod_enabled:
            self.toggle_btn.config(text="AKTIFKAN SKIN MOD: ON", bg=ACCENT_GREEN, fg="#052E16")
            self.bubble_btn.config(text=" ● MCGG SKIN ", fg=ACCENT_GREEN)
            self.bubble_frame.config(highlightbackground=ACCENT_GREEN)
        else:
            self.toggle_btn.config(text="AKTIFKAN SKIN MOD: OFF (Vanilla)", bg=ACCENT_RED, fg="white")
            self.bubble_btn.config(text=" ○ MCGG OFF  ", fg=FG_DIM)
            self.bubble_frame.config(highlightbackground=FG_DIM)

    def toggle_master_mod(self):
        if not GAME_DLL:
            self._prompt_game_folder()
            return
        if self.mod_enabled:
            try:
                if os.path.exists(GAME_DLL):
                    os.remove(GAME_DLL)
                br.remove_mod_root_marker(GAME_DIR)
                self.mod_enabled = False
                self._update_toggle_visual()
                self._set_status("Skin Mod NONAKTIF (version.dll dihapus -> 100% Vanilla, aman akun utama).", ACCENT_GREEN)
            except Exception:
                self._set_status("GAGAL OFF: Tutup game MCGG dulu (version.dll sedang dipakai game).", ACCENT_RED)
        else:
            try:
                shutil.copy2(MASTER_DLL, GAME_DLL)
                br.write_mod_root_marker(GAME_DIR)
                self.mod_enabled = True
                self._update_toggle_visual()
                self._set_status("Skin Mod AKTIF (version.dll terpasang). Klik 'Simpan & Terapkan Skin'.", ACCENT_GREEN)
            except Exception as ex:
                self._set_status(f"Gagal pasang version.dll: {ex}", ACCENT_RED)

    def _sync_game_dll(self):
        if not self.mod_enabled or not os.path.exists(MASTER_DLL) or not GAME_DLL:
            return
        try:
            need_copy = not os.path.exists(GAME_DLL)
            if not need_copy:
                ms = os.stat(MASTER_DLL)
                gs = os.stat(GAME_DLL)
                need_copy = (ms.st_size != gs.st_size) or (int(ms.st_mtime) > int(gs.st_mtime))
            if need_copy:
                shutil.copy2(MASTER_DLL, GAME_DLL)
            br.write_mod_root_marker(GAME_DIR)
        except Exception:
            pass  # Silently skip if MagicChessGoGo.exe is currently running and locks version.dll

    def apply_changes(self):
        if self._is_applying:
            return
        self._is_applying = True
        self.apply_btn.config(state="disabled")
        count = len(self.pending_swaps)
        snapshot_cmd = dict(self.pending_swaps)
        snapshot_board = self.pending_chessboard
        board_name = next((b["name"] for b in self.chessboards if b["skin_id"] == snapshot_board), None)
        board_txt = board_name if board_name else "Origin Remains (Default)"
        self._set_status(f"Menyimpan {count} Commander & Map: {board_txt}...", ACCENT)

        def worker():
            try:
                self._sync_game_dll()
                fss.apply_all_full_swaps(snapshot_cmd)
                fss.apply_chessboard_swap(snapshot_board)
                self.after(0, lambda: self._on_apply_done(count, snapshot_board, None))
            except Exception as ex:
                self.after(0, lambda: self._on_apply_done(count, snapshot_board, str(ex)))

        threading.Thread(target=worker, daemon=True).start()

    def _on_apply_done(self, count, board_id, err):
        self._is_applying = False
        self.apply_btn.config(state="normal")
        if err:
            self._set_status(f"Gagal menerapkan (tutup game dulu jika file terkunci): {err}", ACCENT_RED)
            return
        state = "ON" if self.mod_enabled else "OFF (klik ON dulu!)"
        board_name = next((b["name"] for b in self.chessboards if b["skin_id"] == board_id), None)
        board_msg = f"Map: {board_name}" if board_name else "Map: Origin Remains (Default)"
        self._set_status(f"BERHASIL! {count} Commander + {board_msg} tersimpan ({state}). Restart game.", ACCENT_GREEN)

    def launch_game(self):
        if not GAME_DIR:
            self._prompt_game_folder()
            return
        self._sync_game_dll()
        if LAUNCHER_EXE and os.path.exists(LAUNCHER_EXE):
            subprocess.Popen([LAUNCHER_EXE], cwd=os.path.dirname(LAUNCHER_EXE))
            self._set_status("Membuka MCGG Launcher...", ACCENT)
        else:
            self._set_status(f"Launcher tidak ditemukan: {LAUNCHER_EXE}", ACCENT_RED)


if __name__ == "__main__":
    try:
        app = FloatingSkinOverlay()
        app.mainloop()
    except Exception:
        import traceback
        err_log = os.path.join(MOD_ROOT, "overlay_error.log")
        with open(err_log, "w", encoding="utf-8") as f:
            traceback.print_exc(file=f)
        raise
