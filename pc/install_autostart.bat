@echo off
chcp 65001 >nul
cd /d "%~dp0"

set "PY="
set "BUNDLED="
rem встроенный Python в папке python\ (архив для Windows)
if exist "%~dp0python\python.exe" (
  set "PY="%~dp0python\python.exe""
  set "BUNDLED=1"
)
if not defined PY where py >nul 2>nul && set "PY=py -3"
if not defined PY (
  where python >nul 2>nul && python -c "import sys" >nul 2>nul && set "PY=python"
)
if not defined PY if exist "%LocalAppData%\Programs\Python" (
  for /d %%D in ("%LocalAppData%\Programs\Python\Python3*") do set "PY="%%D\python.exe""
)

if not defined PY (
  echo Python не найден. Устанавливаю через winget...
  winget install -e --id Python.Python.3.12 --scope user --accept-package-agreements --accept-source-agreements
  if errorlevel 1 (
    echo.
    echo Не получилось установить автоматически.
    echo Скачай Python тут: https://www.python.org/downloads/
    echo При установке ОБЯЗАТЕЛЬНО отметь галочку "Add python.exe to PATH".
    start https://www.python.org/downloads/
    pause
    exit /b 1
  )
  echo.
  echo Python установлен. Закрой это окно и запусти start.bat ещё раз.
  pause
  exit /b 0
)

echo Устанавливаю библиотеки...
if not defined BUNDLED %PY% -m pip install -q --disable-pip-version-check -r requirements.txt
if errorlevel 1 (
  echo Ошибка установки библиотек. Проверь интернет.
  pause
  exit /b 1
)
%PY% autostart.py install
echo.
pause
