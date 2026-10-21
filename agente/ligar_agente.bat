@echo off
cd /d C:\JARVIS
title JARVIS - agente de energia do PC
echo Agente de energia ativo. Feche esta janela para desligar.
echo.
echo    POST /sleep     suspende o PC
echo    POST /shutdown  desliga com 30s de atraso
echo    POST /cancel    cancela o desligamento
echo.
.venv\Scripts\python.exe scripts\pc_agent.py --config agente\pc_agent.json
pause
