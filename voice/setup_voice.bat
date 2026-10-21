@echo off
cd /d C:\JARVIS
echo Criando ambiente virtual para o modulo de voz...
python -m venv venv_voice
if errorlevel 1 (
    echo ERRO: nao achei "python" no PATH do Windows. Instale Python 3.10+ de python.org e tente de novo.
    pause
    exit /b 1
)
venv_voice\Scripts\python.exe -m pip install --upgrade pip
venv_voice\Scripts\python.exe -m pip install -r voice\requirements.txt
echo.
echo ============================================
echo Instalacao concluida. Pressione qualquer tecla para fechar.
pause >nul
