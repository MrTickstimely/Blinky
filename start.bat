@echo off
rem One-click start for the Blink Communicator. Double-click this file.
rem Change PAGE if your copy of the page has a different file name.
set PAGE=index.html
cd /d "%~dp0"
start "Prediction server (keep open)" cmd /k uvicorn predict_server:app --port 8001
start "Web page server (keep open)" cmd /k python -m http.server 8000
timeout /t 4 >nul
start "" http://localhost:8000/%PAGE%
