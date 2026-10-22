@echo off
rem Tira o JARVIS da inicializacao do Windows.
title JARVIS - remover da inicializacao
set ARQ=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\JARVIS.vbs
if not exist "%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\JARVIS.vbs" goto nao_tinha
del "%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\JARVIS.vbs"
echo Pronto. O JARVIS nao abre mais sozinho.
goto fim
:nao_tinha
echo O JARVIS ja nao estava na inicializacao.
:fim
pause
