@echo off
rem Installs the Blink Bridge extension into VS Code by copying it to the extensions folder.
set DEST=%USERPROFILE%\.vscode\extensions\blinkteam.blink-bridge-0.1.0
mkdir "%DEST%" 2>nul
copy /y "%~dp0package.json" "%DEST%\" >nul
copy /y "%~dp0extension.js" "%DEST%\" >nul
echo Installed to %DEST%
echo Now close ALL VS Code windows and open VS Code again.
pause
