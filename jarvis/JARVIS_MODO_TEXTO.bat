@echo off
cd /d C:\JARVIS
title JARVIS - modo texto
echo Modo texto: testa o cerebro e as acoes sem precisar de microfone.
echo.
.venv\Scripts\python.exe jarvis\jarvis.py --texto
pause
