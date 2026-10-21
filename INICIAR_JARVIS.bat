@echo off
rem Sobe o centro de comando do JARVIS em http://localhost:8080
cd /d C:\JARVIS
title JARVIS - centro de comando
if not exist .venv\Scripts\python.exe goto sem_venv
start "" http://localhost:8080
.venv\Scripts\python.exe -m jarvis
echo.
echo O JARVIS parou. Veja a mensagem acima.
pause
goto fim
:sem_venv
echo ERRO: nao achei C:\JARVIS\.venv. Rode a opcao 3 do JARVIS.bat primeiro.
pause
:fim
