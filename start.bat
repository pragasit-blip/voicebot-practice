@echo off
rem Start mock CRM, rule server and ngrok, then open the test console (Windows)
set P=%~dp0
start "CRM" powershell -NoExit -Command "cd '%P%data'; python ssw_mock_crm_server.py"
start "API" powershell -NoExit -Command "cd '%P%'; python -m uvicorn app.server:app --port 8000"
start "NGROK" powershell -NoExit -Command "ngrok http 8000"
timeout /t 5 >nul
start http://127.0.0.1:8000/