@echo off
title MCGG PC Modded Launcher (Update-Proof)
set "MOD_DLL=%~dp0bin\version.dll"
set "GAME_DIR=D:\Gim\MCGG\MagicChessGoGo\MagicChessGoGo"
set "LAUNCHER_DIR=D:\Gim\MCGG\MagicChessGoGo"
set "LAUNCHER_EXE=%LAUNCHER_DIR%\moontonmcgglauncher.exe"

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

echo [MCGG Mod Loader] Menjalankan Magic Chess: Go Go Launcher...
echo (Semua custom skin di %~dp0 aman dari updater.exe dan tgrpdownloader.dll)
start "" /d "%LAUNCHER_DIR%" "%LAUNCHER_EXE%"
