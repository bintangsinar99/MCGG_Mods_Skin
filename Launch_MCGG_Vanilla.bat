@echo off
title MCGG PC Vanilla Launcher (Aman Akun Utama)
set "MOD_ROOT=%~dp0"
if "%MOD_ROOT:~-1%"=="\" set "MOD_ROOT=%MOD_ROOT:~0,-1%"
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
    pause
    exit /b 1
)

set "GAME_DLL=%GAME_DIR%\version.dll"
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

if exist "%GAME_DIR%\mcgg_mod_root.txt" del /f /q "%GAME_DIR%\mcgg_mod_root.txt" >nul 2>&1

echo Menjalankan MCGG Launcher resmi...
start "" /d "%LAUNCHER_DIR%" "%LAUNCHER_EXE%"
