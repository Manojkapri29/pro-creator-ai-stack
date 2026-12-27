Set fso = CreateObject("Scripting.FileSystemObject")
Set shell = CreateObject("WScript.Shell")
desktopDir = fso.GetParentFolderName(WScript.ScriptFullName)
appRoot = fso.GetParentFolderName(desktopDir)
pythonw = appRoot & "\.venv\Scripts\pythonw.exe"
If Not fso.FileExists(pythonw) Then
  pythonw = appRoot & "\.venv\Scripts\python.exe"
End If
scriptPath = desktopDir & "\desktop_app.py"
shell.CurrentDirectory = appRoot
shell.Run """" & pythonw & """ """ & scriptPath & """", 0, False
