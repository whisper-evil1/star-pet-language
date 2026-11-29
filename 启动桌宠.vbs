' 星宠语桌宠静默启动器
' 作用：双击后不弹出任何 cmd / 终端黑框，直接以 pythonw 拉起桌宠。
' 原理：WScript.Shell.Run 的第二参数 0 = 隐藏窗口，pythonw.exe 本身无控制台。

Option Explicit

Dim fso, shell, root, pyw, errText, f

Set fso = CreateObject("Scripting.FileSystemObject")
Set shell = CreateObject("WScript.Shell")
root = fso.GetParentFolderName(WScript.ScriptFullName)

' 优先已验证带 tkinter 的解释器；找不到就退回 PATH 里的 pythonw
pyw = "C:\programs\MSYS2\ucrt64\bin\pythonw.exe"
If Not fso.FileExists(pyw) Then pyw = "pythonw.exe"

' 0 = 隐藏窗口；False = 不等待（VBS 立即退出，桌宠独立存活）
On Error Resume Next
shell.Run """" & pyw & """ """ & root & "\pet_app.py""", 0, False
If Err.Number <> 0 Then
    errText = Now & " 启动失败: " & Err.Description & " (" & pyw & ")"
    Err.Clear
    pyw = "python.exe"
    shell.Run """" & pyw & """ """ & root & "\pet_app.py""", 0, False
    If Err.Number <> 0 Then
        errText = errText & vbCrLf & Now & " 备用也失败: " & Err.Description
        Err.Clear
    End If
    ' 静默失败改为落盘，双击没反应时可以查这个文件
    If Not fso.FolderExists(root & "\_raw") Then fso.CreateFolder root & "\_raw"
    Set f = fso.OpenTextFile(root & "\_raw\launch_error.txt", 8, True)
    f.WriteLine errText
    f.Close
End If
On Error GoTo 0
