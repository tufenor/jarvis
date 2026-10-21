@echo off
set DESTINO=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup
if not exist "%DESTINO%\JARVIS_agente.vbs" goto naotinha
del /q "%DESTINO%\JARVIS_agente.vbs"
echo Removido da inicializacao.
goto fim
:naotinha
echo Nao estava instalado.
:fim
echo O agente que ja estiver rodando continua ate reiniciar o PC.
pause
