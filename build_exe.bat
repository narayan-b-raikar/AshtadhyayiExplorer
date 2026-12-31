@echo off
rem Build Ashtadhyayi Explorer as a program folder: dist\AshtadhyayiExplorer\AshtadhyayiExplorer.exe
rem The texts of ashtadhyayi.com are not put in the build: the installer downloads them, and the
rem program offers to download them when it starts without them.
rem Needs Python 3 with pip on this computer. Run it from any folder.
rem build_installer.cmd runs this first, then makes the installer from the program folder.
setlocal
cd /d "%~dp0"

rem Find Python 3: first the py launcher, then python.
set "PY="
py -3 --version >nul 2>&1 && set "PY=py -3"
if not defined PY (
    python --version >nul 2>&1 && set "PY=python"
)
if not defined PY (
    echo Python 3 was not found on this computer.
    echo Install it from python.org, tick "Add python.exe to PATH" in the installer, then run this file again.
    goto :error
)

echo Installing PyInstaller, wxPython, accessible_output2 and vidyut when they are missing or old.
%PY% -m pip install --disable-pip-version-check -q --upgrade pyinstaller -r requirements.txt || goto :error

echo Building the program. This takes a few minutes.
%PY% -m PyInstaller --noconfirm --clean --log-level WARN --windowed --name AshtadhyayiExplorer --collect-all accessible_output2 --collect-all vidyut --runtime-hook tools\portable_hook.py AshtadhyayiExplorer.pyw || goto :error

rem The NVDA controller client, when it is next to this file, goes next to the program.
if exist nvdaControllerClient64.dll copy /y nvdaControllerClient64.dll dist\AshtadhyayiExplorer\ >nul
if exist nvdaControllerClient32.dll copy /y nvdaControllerClient32.dll dist\AshtadhyayiExplorer\ >nul

echo Done: dist\AshtadhyayiExplorer\AshtadhyayiExplorer.exe
if /i not "%~1"=="/nopause" pause
exit /b 0

:error
echo The build failed. The messages above say why.
if /i not "%~1"=="/nopause" pause
exit /b 1
