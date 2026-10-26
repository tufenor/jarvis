Set WshShell = CreateObject("WScript.Shell")
WshShell.CurrentDirectory = "C:\JARVIS"
WshShell.Run """C:\JARVIS\.venv\Scripts\python.exe"" -m jarvis", 0, False