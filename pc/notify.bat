@echo off
chcp 65001 >nul
if exist "%~dp0python\python.exe" (
  "%~dp0python\python.exe" "%~dp0notify.py" %*
  exit /b
)
where py >nul 2>nul && (py -3 "%~dp0notify.py" %*) || (python "%~dp0notify.py" %*)
