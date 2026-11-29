@echo off
cd /d "%~dp0"
rem 一键回到桌面：确保桌宠在跑，然后最小化其它窗口
where pythonw >nul 2>&1
if %errorlevel%==0 (
  start "" /b pythonw "%~dp0tools\desktop_bridge.py" --once
) else (
  start "" /b /min python "%~dp0tools\desktop_bridge.py" --once
)
exit
