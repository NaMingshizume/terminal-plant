@echo off
setlocal
chcp 65001 >nul
title Terminal Plant
call "%~dp0plant.cmd" --interactive
set "PLANT_EXIT=%errorlevel%"
if not "%PLANT_EXIT%"=="0" pause
exit /b %PLANT_EXIT%
