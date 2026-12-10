@echo off
rem Build Ashtadhyayi Explorer as a program folder: dist\AshtadhyayiExplorer\AshtadhyayiExplorer.exe
rem Needs Python 3 with pip on this computer. Run it from any folder.
cd /d "%~dp0"

python -m pip install --upgrade pyinstaller -r requirements.txt || goto :error

rem Bring the text data up to date first. Without internet the data that is here is used.
python tools\fetch_data.py || echo Could not update the data. Building with the data that is here.

python -m PyInstaller --noconfirm --windowed --name AshtadhyayiExplorer --collect-all accessible_output2 --add-data "textdata;textdata" AshtadhyayiExplorer.pyw || goto :error

rem The NVDA controller client, when it is next to this file, goes next to the program.
if exist nvdaControllerClient64.dll copy /y nvdaControllerClient64.dll dist\AshtadhyayiExplorer\ >nul
if exist nvdaControllerClient32.dll copy /y nvdaControllerClient32.dll dist\AshtadhyayiExplorer\ >nul

echo Done: dist\AshtadhyayiExplorer\AshtadhyayiExplorer.exe
goto :eof

:error
echo The build failed. The messages above say why.
exit /b 1
