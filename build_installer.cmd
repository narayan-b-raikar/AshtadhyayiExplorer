@echo off
rem Build the Windows installer of Ashtadhyayi Explorer, dist\AshtadhyayiExplorer-<version>-setup.exe, and the zip of
rem the portable copy, dist\AshtadhyayiExplorer-<version>-portable.zip.
rem Needs Python 3 and NSIS 3 (nsis.sourceforge.io) on this computer. Double-click it, or run it from
rem any folder. It builds the program with build_exe.bat, then the installer with
rem installer\AshtadhyayiExplorer.nsi. The installer does not contain the texts of ashtadhyayi.com:
rem it downloads them while it installs.
setlocal
cd /d "%~dp0"

call build_exe.bat /nopause || goto :error

set "PY=python"
py -3 --version >nul 2>&1 && set "PY=py -3"
%PY% tools\make_portable.py || goto :error

rem Find makensis: on the PATH, or where the NSIS setup puts it.
set "MAKENSIS="
where makensis >nul 2>&1 && set "MAKENSIS=makensis"
if not defined MAKENSIS if exist "%ProgramFiles(x86)%\NSIS\makensis.exe" set "MAKENSIS=%ProgramFiles(x86)%\NSIS\makensis.exe"
if not defined MAKENSIS if exist "%ProgramFiles%\NSIS\makensis.exe" set "MAKENSIS=%ProgramFiles%\NSIS\makensis.exe"
if not defined MAKENSIS goto :nonsis

rem The version of the installer is the version of the program (ashx\__init__.py).
set "VERSION="
for /f "usebackq delims=" %%v in (`%PY% -c "import ashx; print(ashx.VERSION)"`) do set "VERSION=%%v"
if not defined VERSION set "VERSION=1.7.0"

echo Building the installer, version %VERSION%.
"%MAKENSIS%" /V2 /DVERSION=%VERSION% installer\AshtadhyayiExplorer.nsi || goto :error

echo Done: dist\AshtadhyayiExplorer-%VERSION%-setup.exe
pause
exit /b 0

:nonsis
echo NSIS was not found on this computer.
echo Install NSIS 3 from nsis.sourceforge.io, then run this file again.
goto :error

:error
echo The installer was not built. The messages above say why.
pause
exit /b 1
