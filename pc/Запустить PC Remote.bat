@echo off
chcp 65001 >nul
cd /d "%~dp0"
if exist "%~dp0python\pythonw.exe" (
  start "" "%~dp0python\pythonw.exe" "%~dp0server.py"
  exit /b
)
rem без встроенного Python — обычный запуск
call "%~dp0start.bat"
