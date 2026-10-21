@echo off
cd /d C:\JARVIS
title JARVIS - instalacao
echo Instalando o JARVIS. Isso baixa alguns pacotes grandes,
echo entao pode levar varios minutos. Pode deixar rodando.
echo.
.venv\Scripts\python.exe -m pip install --upgrade pip
.venv\Scripts\python.exe -m pip install -r jarvis\requirements.txt
echo.
echo ============================================
echo Instalacao terminada.
echo.
echo Falta o cerebro: instale o Ollama em ollama.com
echo e depois rode no terminal:   ollama pull qwen2.5:7b
echo ============================================
pause
