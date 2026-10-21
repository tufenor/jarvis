@echo off
title JARVIS - instalar agente na inicializacao
set DESTINO=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup
echo Instalando o agente de energia na inicializacao do Windows...
echo.
copy /Y "C:\JARVIS\agente\iniciar_oculto.vbs" "%DESTINO%\JARVIS_agente.vbs" >nul 2>&1
if errorlevel 1 goto falhou
echo [OK] Instalado na inicializacao.
echo      %DESTINO%\JARVIS_agente.vbs
goto iniciar

:falhou
echo [ERRO] Nao consegui copiar para a pasta de inicializacao.
echo        Pasta: %DESTINO%
goto fim

:iniciar
echo.
echo Iniciando o agente agora...
start "" wscript.exe "C:\JARVIS\agente\iniciar_oculto.vbs"
timeout /t 4 >nul
echo.
if exist "C:\JARVIS\agente\agente.log" goto subiu
echo [AVISO] O agente nao gerou log. Pode nao ter subido.
goto fim

:subiu
echo [OK] Agente rodando. Ultimas linhas do log:
echo.
type "C:\JARVIS\agente\agente.log"

:fim
echo.
pause
