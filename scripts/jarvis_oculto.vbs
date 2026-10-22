' Abre o JARVIS sem janela de terminal, no login do Windows.
' A espera existe porque a rede e o audio costumam demorar a subir depois do login;
' sem ela o JARVIS nasce sem placa e sem microfone e so se recupera no proximo ciclo.
Set shell = CreateObject("WScript.Shell")
WScript.Sleep 25000
shell.CurrentDirectory = "C:\JARVIS"
shell.Run """C:\JARVIS\.venv\Scripts\pythonw.exe"" -m jarvis", 0, False
