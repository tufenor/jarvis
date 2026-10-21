@echo off
cd /d C:\JARVIS
echo [%date% %time%] agente iniciando >> agente\agente.log
.venv\Scripts\python.exe scripts\pc_agent.py --config agente\pc_agent.json >> agente\agente.log 2>&1
echo [%date% %time%] agente PAROU >> agente\agente.log
