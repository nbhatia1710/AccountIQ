@echo off
setlocal
cd /d "%~dp0"
echo [AccountIQ] Creating virtual environment...
python -m venv .venv
if errorlevel 1 exit /b 1
echo [AccountIQ] Installing dependencies...
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 exit /b 1
echo [AccountIQ] Initializing database...
".venv\Scripts\python.exe" -m scripts.init_db
if errorlevel 1 exit /b 1
echo [AccountIQ] Seeding demo dataset...
".venv\Scripts\python.exe" -m scripts.seed_demo
if errorlevel 1 exit /b 1
echo [AccountIQ] Setup complete. Run start_windows.bat to launch.
pause
