@echo off
cd /d "%~dp0"
where pythonw >nul 2>nul
if %errorlevel%==0 (
    start "" pythonw "windows\debate_timer.py"
) else (
    python "windows\debate_timer.py"
)
