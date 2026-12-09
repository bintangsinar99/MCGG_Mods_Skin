@echo off
set "MOD_ROOT=%~dp0"
if "%MOD_ROOT:~-1%"=="\" set "MOD_ROOT=%MOD_ROOT:~0,-1%"
set "GAME_DIR="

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
    echo [OK] Mod loader dihapus dari %GAME_DIR%. Game kembali 100%% vanilla.
    echo (File mod di %MOD_ROOT% tetap aman dan tidak dihapus.)
) else (
    echo [INFO] version.dll memang tidak terpasang di %GAME_DIR%.
)

if exist "%GAME_DIR%\mcgg_mod_root.txt" del /f /q "%GAME_DIR%\mcgg_mod_root.txt" >nul 2>&1
pause
