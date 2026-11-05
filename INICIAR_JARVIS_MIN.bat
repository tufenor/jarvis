@echo off
rem Lancador usado somente pela inicializacao automatica do Windows.
rem O console do processo fica minimizado; a interface do JARVIS continua visivel.
cd /d C:\JARVIS
if not exist .venv\Scripts\python.exe exit /b 1
start "JARVIS" /min "%CD%\.venv\Scripts\python.exe" -m jarvis
exit /b 0
