@echo off
title MCGG PC Modded Launcher (Update-Proof)
set "MOD_ROOT=%~dp0"
if "%MOD_ROOT:~-1%"=="\" set "MOD_ROOT=%MOD_ROOT:~0,-1%"
set "MOD_DLL=%MOD_ROOT%\bin\version.dll"
set "GAME_DIR="
set "LAUNCHER_DIR="
set "LAUNCHER_EXE="

where py >nul 2>&1
if %errorlevel%==0 (
    for /f "usebackq tokens=1,* delims==" %%A in (`py -3 "%MOD_ROOT%\bundle_repacker.py" --bat-env 2^>nul`) do set "%%A=%%B"
) else (
    for /f "usebackq tokens=1,* delims==" %%A in (`python "%MOD_ROOT%\bundle_repacker.py" --bat-env 2^>nul`) do set "%%A=%%B"
)

if not defined GAME_DIR (
    echo [ERROR] Lokasi instalasi Magic Chess: Go Go tidak ditemukan otomatis!
    echo Silakan buka MCGG_Skin_Overlay.bat terlebih dahulu untuk memilih folder game.
    pause
    exit /b 1
)

echo [MCGG Mod Loader] Folder game: %GAME_DIR%
echo [MCGG Mod Loader] Memeriksa version.dll...
if not exist "%MOD_DLL%" (
    echo [ERROR] Master DLL tidak ditemukan di %MOD_DLL%
    pause
    exit /b 1
)

fc /b "%MOD_DLL%" "%GAME_DIR%\version.dll" >nul 2>&1
if errorlevel 1 (
    echo [MCGG Mod Loader] Memasang / memulihkan version.dll ke folder game...
    copy /y "%MOD_DLL%" "%GAME_DIR%\version.dll" >nul
    if errorlevel 1 (
        echo [ERROR] Gagal menyalin version.dll! Tutup game terlebih dahulu jika sedang berjalan.
        pause
        exit /b 1
    )
    echo [OK] version.dll siap!
) else (
    echo [OK] version.dll sudah terpasang dan sesuai.
)

> "%GAME_DIR%\mcgg_mod_root.txt" echo %MOD_ROOT%

echo [MCGG Mod Loader] Menjalankan Magic Chess: Go Go Launcher...
echo (Semua custom skin di %MOD_ROOT% aman dari updater.exe dan tgrpdownloader.dll)
start "" /d "%LAUNCHER_DIR%" "%LAUNCHER_EXE%"
