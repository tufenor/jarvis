@echo off
rem Faz o JARVIS abrir sozinho quando o Windows liga.
rem Sem blocos entre parenteses: eles quebram .bat (regra do projeto).
cd /d C:\JARVIS
title JARVIS - instalar na inicializacao
set ALVO=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\JARVIS.vbs
if not exist .venv\Scripts\pythonw.exe goto sem_venv
copy /Y "C:\JARVIS\scripts\jarvis_oculto.vbs" "%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\JARVIS.vbs" >nul
if errorlevel 1 goto falhou
echo.
echo PRONTO. O JARVIS vai abrir sozinho no proximo login do Windows.
echo Para desfazer, rode REMOVER_DA_INICIALIZACAO.bat
echo.
echo Abrindo agora para conferir...
start "" wscript.exe "C:\JARVIS\scripts\jarvis_oculto.vbs"
goto fim
:sem_venv
echo ERRO: nao achei C:\JARVIS\.venv\Scripts\pythonw.exe
goto fim
:falhou
echo ERRO: nao consegui copiar para a pasta Inicializar.
:fim
pause
