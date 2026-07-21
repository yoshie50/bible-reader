' Silent launcher for Bible Reader — runs pythonw.exe with no console window.
Set WshShell = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")

pythonw_path = "C:\Users\kondr\AppData\Local\hermes\hermes-agent\venv\Scripts\pythonw.exe"

' Resolve script_path relative to this .vbs file's own folder, so moving the
' app folder doesn't break the shortcut.
script_path = fso.BuildPath(fso.GetParentFolderName(WScript.ScriptFullName), "bible_reader.py")

If Not fso.FileExists(pythonw_path) Then
    MsgBox "pythonw.exe not found at:" & vbCrLf & pythonw_path & vbCrLf & _
           "Update bible_reader.vbs with the correct venv path.", vbExclamation, "Bible Reader"
    WScript.Quit 1
End If

WshShell.Run Chr(34) & pythonw_path & Chr(34) & " " & Chr(34) & script_path & Chr(34), 0, False
