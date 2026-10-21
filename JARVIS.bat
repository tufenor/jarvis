@echo off
setlocal enabledelayedexpansion
cd /d C:\JARVIS
title J.A.R.V.I.S.
color 0B

:menu
cls
echo.
echo   ==========================================================
echo               J . A . R . V . I . S .
echo   ==========================================================
echo.
echo    DIAGNOSTICO
echo      1  -  Ver o que esta pronto e o que falta
echo      2  -  Procurar a placa e mostrar o IP dela
echo.
echo    CONFIGURAR  (uma vez so)
echo      3  -  Instalar tudo que o JARVIS precisa
echo      4  -  Configurar o Wi-Fi da placa
echo      5  -  Gravar o firmware na placa
echo.
echo    LIGAR
echo      6  -  LIGAR O JARVIS  (tudo de uma vez)
echo      7  -  So a vigilancia
echo      8  -  So o guardiao do sono
echo      9  -  So a escuta de voz
echo.
echo    TESTES
echo      T  -  Testar os sensores
echo      A  -  Testar o alerta de invasao
echo.
echo      0  -  Sair
echo.
echo   ==========================================================
echo.
set /p escolha=   Escolha uma opcao e aperte Enter:

if /i "%escolha%"=="1" goto diagnostico
if /i "%escolha%"=="2" goto placa
if /i "%escolha%"=="3" goto instalar
if /i "%escolha%"=="4" goto wifi
if /i "%escolha%"=="5" goto firmware
if /i "%escolha%"=="6" goto ligartudo
if /i "%escolha%"=="7" goto vigilancia
if /i "%escolha%"=="8" goto sono
if /i "%escolha%"=="9" goto voz
if /i "%escolha%"=="T" goto sensores
if /i "%escolha%"=="A" goto alerta
if /i "%escolha%"=="0" goto fim
goto menu

:diagnostico
cls
.venv\Scripts\python.exe _verificar.py
pause
goto menu

:placa
cls
echo Procurando a placa...
.venv\Scripts\python.exe -m serial.tools.list_ports -v
echo.
echo Reiniciando a placa e lendo o que ela diz (15s)...
echo.
.venv\Scripts\mpremote.exe connect COM7 reset 2>nul
.venv\Scripts\python.exe scripts\escutar_boot.py COM7 15
echo.
echo Procure acima a linha que comeca com CONTROLE: - ali esta o IP.
pause
goto menu

:instalar
cls
echo Instalando tudo. Isso pode levar alguns minutos.
echo.
.venv\Scripts\python.exe -m pip install --upgrade pip
.venv\Scripts\python.exe -m pip install pyserial requests opencv-python psutil
echo.
echo ==========================================================
echo Pronto. O modulo de voz e instalado separado,
echo em voice\setup_voice.bat
echo ==========================================================
pause
goto menu

:wifi
cls
.venv\Scripts\python.exe scripts\configurar_wifi.py
pause
goto menu

:firmware
cls
echo Gravando o firmware na placa...
.venv\Scripts\mpremote.exe connect COM7 fs cp firmware\micropython\main_network.py :main.py
.venv\Scripts\mpremote.exe connect COM7 reset
echo.
echo Firmware enviado.
pause
goto menu

:ligartudo
cls
echo Ligando o JARVIS...
echo.
echo  - vigilancia
start "JARVIS vigilancia" cmd /c "cd /d C:\JARVIS && .venv\Scripts\python.exe seguranca\jarvis_seguranca.py & pause"
timeout /t 2 >nul
echo  - guardiao do sono
start "JARVIS sono" cmd /c "cd /d C:\JARVIS\sono && C:\JARVIS\.venv\Scripts\python.exe dormir_inteligente.py & pause"
timeout /t 2 >nul
echo  - escuta de voz
if exist venv_voice\Scripts\python.exe (
  start "JARVIS voz" cmd /c "cd /d C:\JARVIS && venv_voice\Scripts\python.exe voice\wakeword_listener.py & pause"
) else (
  echo    ^(modulo de voz ainda nao instalado - pulando^)
)
echo.
echo ==========================================================
echo  JARVIS ligado. Abriu uma janela para cada modulo.
echo  Fechar uma janela desliga aquele modulo.
echo ==========================================================
pause
goto menu

:vigilancia
cls
.venv\Scripts\python.exe seguranca\jarvis_seguranca.py
pause
goto menu

:sono
cls
cd /d C:\JARVIS\sono
C:\JARVIS\.venv\Scripts\python.exe dormir_inteligente.py
cd /d C:\JARVIS
pause
goto menu

:voz
cls
if exist venv_voice\Scripts\python.exe (
  venv_voice\Scripts\python.exe voice\wakeword_listener.py
) else (
  echo O modulo de voz ainda nao foi instalado.
  echo De dois cliques em voice\setup_voice.bat primeiro.
)
pause
goto menu

:sensores
cls
echo Lendo os sensores por 18 segundos...
echo.
.venv\Scripts\python.exe scripts\teste_completo_serial.py COM7
pause
goto menu

:alerta
cls
echo Testando a tela vermelha e a voz.
echo A tela vai ficar vermelha por 20 segundos - e o teste.
echo.
timeout /t 3 >nul
.venv\Scripts\python.exe seguranca\alerta_invasor.py
goto menu

:fim
endlocal
exit
