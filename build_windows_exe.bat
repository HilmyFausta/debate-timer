@echo off
cd /d "%~dp0"
echo Installing PyInstaller...
pip install --upgrade pyinstaller
echo Building standalone DebateTimer.exe...
pyinstaller --onefile --noconsole --name "DebateTimer" "windows\debate_timer.py"
echo.
echo Done! File EXE berada di folder: dist\DebateTimer.exe
pause
