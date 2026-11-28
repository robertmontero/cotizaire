Option Explicit
Dim shell, fso, root
Set shell = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")
root = fso.GetParentFolderName(WScript.ScriptFullName)
shell.CurrentDirectory = root
' start_app.bat /oculto arranca Cotizaire sin ventana. Si debe instalar Python
' o reparar el entorno virtual, abre su propia ventana visible con el progreso.
shell.Run "cmd.exe /c """"" & root & "\start_app.bat"" /oculto""", 0, False
Set fso = Nothing
Set shell = Nothing
