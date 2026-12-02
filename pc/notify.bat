@echo off
chcp 65001 >nul
where py >nul 2>nul && (py -3 "%~dp0notify.py" %*) || (python "%~dp0notify.py" %*)
