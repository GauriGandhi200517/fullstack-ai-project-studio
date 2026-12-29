@echo off
setlocal
cd /d "%~dp0"
where python >nul 2>&1
if errorlevel 1 (
  echo Python 3.10 or newer is required. No dependencies are installed automatically.
  echo Open README.md for instructions.
  pause
  exit /b 1
)
echo LaunchForge Studio is local-only. Open http://127.0.0.1:8091/ in your browser.
echo Press Ctrl+C to stop. No background process or paid API is started.
python server.py --port 8091
pause
