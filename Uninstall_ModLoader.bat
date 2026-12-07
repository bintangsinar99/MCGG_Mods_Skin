@echo off
set "GAME_DLL=D:\Gim\MCGG\MagicChessGoGo\MagicChessGoGo\version.dll"
if exist "%GAME_DLL%" (
    del /f /q "%GAME_DLL%"
    echo [OK] Mod loader dihapus. Game kembali 100%% vanilla.
    echo (File mod di %~dp0 tetap aman dan tidak dihapus.)
) else (
    echo [INFO] version.dll memang tidak terpasang.
)
pause
