@echo off
:: Launch DocFerry GUI using the local .venv environment
cd /d "%~dp0"

if exist ".venv\Scripts\pythonw.exe" (
    start "" ".venv\Scripts\pythonw.exe" "md_tool_gui.py"
    exit /b 0
)

where pythonw >nul 2>nul
if not errorlevel 1 (
    start "" pythonw "md_tool_gui.py"
) else (
    echo [ERROR] Python not found. Please install Python 3.12 first.
    pause
)
