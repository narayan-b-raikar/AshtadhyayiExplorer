@echo off
rem Run Ashtadhyayi Explorer from the source, with no building.
rem Double-click this file, or run it from any folder. It finds Python, installs wxPython and
rem accessible_output2 (and vidyut, the grammar engine for the prakriya) the first time (or when they are missing), then opens the program.
setlocal
cd /d "%~dp0"
title Ashtadhyayi Explorer

rem Find Python 3: first the py launcher, then python.
set "PY="
py -3 --version >nul 2>&1 && set "PY=py -3"
if not defined PY (
    python --version >nul 2>&1 && set "PY=python"
)
if not defined PY (
    echo Python 3 was not found on this computer.
    echo Install it from python.org, tick "Add python.exe to PATH" in the installer, then run this file again.
    goto :fail
)

rem Install what the program needs, only when something is missing.
%PY% -c "import wx, accessible_output2, vidyut.prakriya" >nul 2>&1
if errorlevel 1 (
    echo Installing wxPython, accessible_output2 and vidyut. This happens once and can take a few minutes.
    %PY% -m pip install --disable-pip-version-check -q -r requirements.txt
    if errorlevel 1 (
        echo Could not install what the program needs. The messages above say why.
        echo Check the internet connection and run this file again.
        goto :fail
    )
)

echo Opening Ashtadhyayi Explorer. This window closes when you close the program.
%PY% AshtadhyayiExplorer.pyw %*
if errorlevel 1 (
    echo The program stopped with an error. The messages above say why.
    echo The error log is errors.log in the data folder next to the program.
    goto :fail
)
exit /b 0

:fail
echo Press any key to close this window.
pause >nul
exit /b 1
