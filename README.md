# MCGG PC Skin Mod (Update-Proof + Floating Overlay)

Mod skin lokal (**client-side**) untuk **Magic Chess: Go Go (MCGG) versi PC**, dilengkapi **Floating Overlay** untuk memilih **43+ Commander (298+ skin)** — lengkap dengan Model, Animasi, Interaksi Board, Efek Skill/VFX, & Suara — serta **70+ Chessboard (Map)** dari tier Default hingga Legend (termasuk varian **Spirit Sanctuary (Dunia Bawah)** dengan transisi masuk match).

Semua mod disimpan secara eksternal di folder ini sehingga **file game asli tidak diubah** dan **tidak akan tertimpa oleh `updater.exe` maupun `tgrpdownloader.dll`**.

> **PERINGATAN KEAMANAN AKUN:**
> Penggunaan mod DLL (`version.dll`) dan modifikasi aset tetap melanggar Terms of Service Moonton dan **memiliki risiko terkena ban** (mulai dari peringatan, ban sementara, hingga permanen).
> - **Gunakan hanya di akun cadangan / smurf.**
> - Sebelum login ke **akun utama**, wajib tutup game lalu matikan mod lewat toggle **OFF (Vanilla)** di overlay atau jalankan `Launch_MCGG_Vanilla.bat` (atau `Uninstall_ModLoader.bat`).

---

## 1. Kebutuhan Awal (Laptop / PC Baru)

1. **Windows 10 / 11 (64-bit)** dengan **Magic Chess: Go Go (PC)** sudah terpasang.
2. **Python 3.10 atau lebih baru** (unduh dari [python.org](https://www.python.org/downloads/)):
   - Saat install, pastikan mencentang **"Add python.exe to PATH"** dan **"Use py launcher"** (terpasang otomatis secara default).
3. **Library `lz4` untuk Python** — buka **CMD** atau **PowerShell** lalu jalankan sekali saja:
   ```cmd
   py -3 -m pip install lz4
   ```

---

## 2. Deteksi Lokasi Game Otomatis (Plug & Play)

Untuk penggunaan pertama kali di laptop/PC baru, **kamu tidak perlu mengatur path atau mengedit file apa pun**:
- Folder `MCGG_Mods_Skin` boleh ditaruh di mana saja (Desktop, `Downloads`, `D:\`, `C:\`, dll.).
- Saat membuka **`MCGG_Skin_Overlay.bat`** atau launcher `.bat`, script akan otomatis mendeteksi lokasi instalasi **Magic Chess: Go Go** lewat shortcut Windows, registry, `Player.log`, maupun semua drive (`C:\`, `D:\`, dst.) dan menyimpannya ke `game_path.json`.
- Jika game dipasang di folder yang sangat tersembunyi dan belum terdeteksi otomatis, overlay akan memunculkan jendela pemilihan folder sekali saja.
- `bin\version.dll` juga otomatis membaca lokasi folder mod melalui `mcgg_mod_root.txt`, jadi **tidak perlu kompilasi ulang C++**.

---

## 3. Struktur Folder (`MCGG_Mods_Skin`)

| File / Folder | Fungsi |
| :--- | :--- |
| **`MCGG_Skin_Overlay.bat`** | **Aplikasi utama (Overlay melayang)** untuk pilih Commander, pilih Chessboard, toggle ON/OFF, dan buka launcher. |
| **`Launch_MCGG_Modded.bat`** | Memastikan `version.dll` terpasang di folder game lalu menjalankan launcher MCGG. |
| **`Launch_MCGG_Vanilla.bat`** | Menghapus `version.dll` dari folder game lalu menjalankan launcher MCGG **100% bersih (untuk akun utama)**. |
| **`Uninstall_ModLoader.bat`** | Menghapus `version.dll` dari folder game tanpa membuka launcher. |
| `skin_overlay.py` | Script antarmuka overlay (Commander + Chessboard + Mini Bubble). |
| `full_skin_swapper.py` | Engine patch tabel skin (`MCHeroCostume`, `HeroSkinInteraction*`, `GameResAlternative_MC`, `IndividualMapSkin`, `MCMapinteraction`). |
| `bundle_repacker.py` | Pembaca/penulis format `UnityFS` (`LZMA` / `LZ4HC`) serta deteksi otomatis lokasi instalasi MCGG (`game_path.json`). |
| `bin\version.dll` | Master proxy DLL portabel (lock-free, 0 disk I/O di hot path) yang disalin otomatis ke folder game saat mode Mod aktif. |
| `bundles\` | Hasil file `.unity3d` mod yang aktif dipakai game (aman dari timpaan updater). |
| `config.ini` | Konfigurasi `version.dll` (`enabled`, `hook_unityplayer`, `hook_gameassembly`, `debug_log`). |
| `full_swaps.json`, `chessboard_swap.json`, `game_path.json` | Simpanan lokal pilihan skin Commander, Chessboard, dan lokasi folder game. |
| `src\version_proxy.cpp` & `src\version.def` | Source code C++ `version.dll` (jika suatu saat ingin recompile). |

---

## 4. Cara Menggunakan (Langkah demi Langkah)

### A. Mengaktifkan & Memilih Skin
1. Pastikan game **Magic Chess: Go Go** sedang **tertutup** terlebih dahulu.
2. Klik 2x **`MCGG_Skin_Overlay.bat`**.
3. Pastikan tombol kiri atas berwarna hijau: **`AKTIFKAN SKIN MOD: ON`**.
4. Pilih skin yang diinginkan:
   - Tab **`Commander`**: pilih Commander di kolom kiri, lalu pilih skin di kolom kanan — atau klik **`★ Semua Hero -> Skin Tertinggi`** untuk otomatis memilih skin tier tertinggi di semua Commander.
   - Tab **`Chessboard`**: pilih map (atau klik **`★ Chessboard Tertinggi (LEGEND)`**). Untuk Chessboard Exorcist, tersedia varian **`Spirit Sanctuary (Dunia Bawah)`** yang memutar transisi Dunia Atas → Dunia Bawah saat masuk match.
5. Klik tombol biru **`Simpan & Terapkan Skin`**.
6. Buka game lewat tombol **`Buka Launcher Game`** di overlay atau klik 2x **`Launch_MCGG_Modded.bat`**.
7. **Di dalam game:** pilih **skin Default** Commander (atau **Origin Remains** untuk Chessboard) — slot Default tidak terkunci dan otomatis menampilkan model, animasi, interaksi, efek skill, serta suara dari skin pilihanmu.
8. Klik **`— Mini`** di pojok kanan atas overlay untuk mengecilkannya menjadi tombol melayang kecil (**`● MCGG SKIN`**) yang bisa digeser ke sudut layar.

*(Catatan: MCGG membaca tabel skin sekali saat game pertama kali dibuka, sehingga setiap mengubah pilihan skin di overlay, tutup lalu buka ulang game agar perubahan tampil.)*

### B. Kembali ke Mode Bersih / Vanilla (Wajib untuk Akun Utama)
1. Tutup game **Magic Chess: Go Go** sepenuhnya.
2. Klik 2x **`Launch_MCGG_Vanilla.bat`** *(atau klik **`AKTIFKAN SKIN MOD: ON`** di overlay hingga berubah merah menjadi **`OFF (Vanilla)`**)*.
3. Pastikan tidak ada file `version.dll` di folder game (`<Folder Game>\MagicChessGoGo\version.dll`) sebelum login akun utama.

---

## 5. Troubleshooting

- **Overlay tidak mau terbuka saat klik `MCGG_Skin_Overlay.bat`:**
  - Pastikan Python sudah terpasang dan `lz4` sudah diinstall: `py -3 -m pip install lz4`.
  - Cek file `overlay_error.log` (jika muncul) untuk melihat pesan errornya.
- **Gagal mematikan mod (`OFF`) atau gagal menyalin `version.dll`:**
  - Artinya `MagicChessGoGo.exe` masih berjalan di background dan mengunci file. Tutup game sepenuhnya (cek Task Manager jika perlu) lalu ulangi.
- **Game habis update patch besar dan skin kembali ke default:**
  - Buka game lewat **`Launch_MCGG_Modded.bat`** (otomatis memasang ulang `version.dll` jika terhapus saat update).
  - Lalu buka **`MCGG_Skin_Overlay.bat`** dan klik **`Simpan & Terapkan Skin`** ulang agar file tabel di `bundles\` menyesuaikan isi patch terbaru.
- **Catatan animasi kill / finisher & transisi Chessboard:**
  - Tabel cutscene kill-finisher (`MCAnimation.unity3d`) dan logika `BattleMapDisplay` sengaja dibiarkan vanilla agar tidak memicu *out-of-sync* (`Error tidak diketahui`) saat match berlangsung. Untuk Chessboard Exorcist, gunakan varian **`Spirit Sanctuary (Dunia Bawah)`** yang memutar transisi visual ke Dunia Bawah secara aman *client-side*.
