@echo off
title AI-Assisted OSPF Hello Protocol & Neighbor Stability System
echo Starting Hybrid AI OSPF Monitoring System (Trained ML + Gemini AI + Packet Tracer 8.x)...
echo Waiting 4 seconds for server startup, then opening http://127.0.0.1:8000 ...
start "" /b cmd /c "timeout /t 4 /nobreak >nul & start http://127.0.0.1:8000"
python "d:\Hello packet AI\app.py"
pause
