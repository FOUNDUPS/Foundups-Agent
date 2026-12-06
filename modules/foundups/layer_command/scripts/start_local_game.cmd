@echo off
set PYTHONDONTWRITEBYTECODE=1
cd /d "%~dp0..\..\..\.."
"O:\Foundups-Agent\.venv\Scripts\python.exe" -B -m modules.foundups.layer_command.src.local_web --port 8768
