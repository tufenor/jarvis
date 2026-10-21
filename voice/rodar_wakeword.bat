@echo off
cd /d C:\JARVIS
venv_voice\Scripts\python.exe voice\wakeword_listener.py
echo.
echo Pressione qualquer tecla para fechar.
pause >nul
