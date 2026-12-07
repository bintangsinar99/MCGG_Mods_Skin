@echo off
title MCGG PC Vanilla Launcher (Aman Akun Utama)
set "GAME_DLL=D:\Gim\MCGG\MagicChessGoGo\MagicChessGoGo\version.dll"
set "LAUNCHER_DIR=D:\Gim\MCGG\MagicChessGoGo"
set "LAUNCHER_EXE=%LAUNCHER_DIR%\moontonmcgglauncher.exe"

if exist "%GAME_DLL%" (
    del /f /q "%GAME_DLL%"
    if exist "%GAME_DLL%" (
        echo [ERROR] Gagal menghapus version.dll! Tutup game MCGG terlebih dahulu.
        pause
        exit /b 1
    )
    echo [OK] version.dll dihapus. Game 100%% Vanilla!
) else (
    echo [OK] Game sudah 100%% Vanilla.
)

echo Menjalankan MCGG Launcher resmi...
start "" /d "%LAUNCHER_DIR%" "%LAUNCHER_EXE%"
