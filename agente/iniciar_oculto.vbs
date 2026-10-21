Set shell = CreateObject("WScript.Shell")
' 0 = janela oculta, False = nao espera terminar
shell.Run "cmd /c ""C:\JARVIS\agente\_rodar_agente.bat""", 0, False
