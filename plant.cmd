@echo off
setlocal
set "TERMINAL_PLANT_UTC_OFFSET=+08:00"
pushd "%~dp0" || exit /b 1
if exist ".runtime\python.exe" (
    ".runtime\python.exe" -B -m plant --data-dir "%~dp0data" %*
) else (
    where py.exe >nul 2>nul
    if errorlevel 1 (
        echo Install Python 3.12 or later with the Windows Python launcher enabled.
        popd
        exit /b 1
    )
    py -3 -B -m plant --data-dir "%~dp0data" %*
)
set "PLANT_EXIT=%errorlevel%"
popd
exit /b %PLANT_EXIT%
