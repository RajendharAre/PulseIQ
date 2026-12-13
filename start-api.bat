@echo off
set "PYTHONPATH=%~dp0src"
"%~dp0.venv\Scripts\python.exe" -m uvicorn pulseiq.api.main:app --host 127.0.0.1 --port 8000
