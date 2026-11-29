@echo off
cd /d "%~dp0"
rem 先拉起本地桥接（只监听 127.0.0.1），主界面的「去桌面」靠它一键回到桌面
where pythonw >nul 2>&1
if %errorlevel%==0 (
  start "" /b pythonw "%~dp0tools\desktop_bridge.py"
) else (
  start "" /b /min python "%~dp0tools\desktop_bridge.py"
)
python "%~dp0open_page.py" "showcase/home.html" 2>nul
if errorlevel 1 start "" "%~dp0showcase\home.html"
exit
