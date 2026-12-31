; Installer of Ashtadhyayi Explorer. Build it with build_installer.cmd, which first builds the program
; (dist\AshtadhyayiExplorer) with build_exe.bat, then runs:
;     makensis /DVERSION=1.7.0 installer\AshtadhyayiExplorer.nsi
;
; It installs for the person who runs it, in their own folder (no administrator rights are needed), so
; the program can keep its settings, bookmarks, notes and the texts in the data folder next to itself.
; The texts of ashtadhyayi.com are not inside the installer: the part "Download the texts now" runs
; the program with --get-data, which downloads them from GitHub and shows its progress.

Unicode true
!include "MUI2.nsh"
!include "LogicLib.nsh"
!include "FileFunc.nsh"

!ifndef VERSION
  !define VERSION "1.7.0"
!endif
!define APPNAME "Ashtadhyayi Explorer"
!define EXE "AshtadhyayiExplorer.exe"
!define SOURCE "..\dist\AshtadhyayiExplorer"
!define REGKEY "Software\AshtadhyayiExplorer"
!define UNINSTKEY "Software\Microsoft\Windows\CurrentVersion\Uninstall\AshtadhyayiExplorer"

Name "${APPNAME} ${VERSION}"
OutFile "..\dist\AshtadhyayiExplorer-${VERSION}-setup.exe"
RequestExecutionLevel user
InstallDir "$LOCALAPPDATA\Programs\AshtadhyayiExplorer"
InstallDirRegKey HKCU "${REGKEY}" "InstallDir"
SetCompressor /SOLID lzma
ShowInstDetails show
ShowUninstDetails show

VIProductVersion "${VERSION}.0"
VIAddVersionKey "ProductName" "${APPNAME}"
VIAddVersionKey "FileDescription" "${APPNAME} setup"
VIAddVersionKey "FileVersion" "${VERSION}"
VIAddVersionKey "ProductVersion" "${VERSION}"
VIAddVersionKey "LegalCopyright" "GNU General Public License v3"

!define MUI_ABORTWARNING
!define MUI_COMPONENTSPAGE_SMALLDESC
; The license is shown for information: the GPL asks for no agreement, so the button is Next.
!define MUI_LICENSEPAGE_BUTTON "$(^NextBtn)"
!define MUI_LICENSEPAGE_TEXT_BOTTOM "Ashtadhyayi Explorer is free software under the GNU General Public License, version 3. Press Next to go on."
!define MUI_DIRECTORYPAGE_TEXT_TOP "Ashtadhyayi Explorer is installed for you alone, in a folder of your own. A folder such as Program Files needs administrator rights and does not work here."
!define MUI_FINISHPAGE_RUN "$INSTDIR\${EXE}"
!define MUI_FINISHPAGE_RUN_TEXT "Open Ashtadhyayi Explorer now"

!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_LICENSE "..\LICENSE"
!insertmacro MUI_PAGE_COMPONENTS
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "English"

; Windows does not let go of the files of a program that is open: ask to close it, and change nothing before.
!macro CLOSED ID
  again_${ID}:
  Delete "$INSTDIR\${EXE}"
  ${If} ${FileExists} "$INSTDIR\${EXE}"
    MessageBox MB_RETRYCANCEL|MB_ICONEXCLAMATION "Ashtadhyayi Explorer is open. Close it, then press Retry." /SD IDCANCEL IDRETRY again_${ID}
    SetErrorLevel 2
    Abort "Ashtadhyayi Explorer is open. Nothing was changed."
  ${EndIf}
!macroend

Var Portable

; A portable copy keeps everything in its own folder: no shortcuts, no uninstaller, nothing in the registry. The installer
; brings one up to date when portable.txt is in the chosen folder, or makes one with the word /PORTABLE:
;     AshtadhyayiExplorer-1.7.0-setup.exe /PORTABLE /D=E:\Books\AshtadhyayiExplorer
Function .onInit
  StrCpy $Portable 0
  ${GetParameters} $R0
  ClearErrors
  ${GetOptions} $R0 "/PORTABLE" $R1
  ${IfNot} ${Errors}
    StrCpy $Portable 1
  ${EndIf}
FunctionEnd

Section "Ashtadhyayi Explorer (required)" SecProgram
  SectionIn RO
  ${If} ${FileExists} "$INSTDIR\portable.txt"
    StrCpy $Portable 1
  ${EndIf}
  !insertmacro CLOSED install
  SetOutPath "$INSTDIR"
  ; An earlier version is replaced. The data folder (settings, bookmarks, notes, texts) stays.
  RMDir /r "$INSTDIR\_internal"
  File /r "${SOURCE}\*.*"
  ${If} $Portable == 1
    File "portable.txt"
    Goto done
  ${EndIf}
  WriteUninstaller "$INSTDIR\Uninstall.exe"

  CreateDirectory "$SMPROGRAMS\${APPNAME}"
  CreateShortcut "$SMPROGRAMS\${APPNAME}\${APPNAME}.lnk" "$INSTDIR\${EXE}"
  CreateShortcut "$SMPROGRAMS\${APPNAME}\Uninstall ${APPNAME}.lnk" "$INSTDIR\Uninstall.exe"

  WriteRegStr HKCU "${REGKEY}" "InstallDir" "$INSTDIR"
  WriteRegStr HKCU "${UNINSTKEY}" "DisplayName" "${APPNAME}"
  WriteRegStr HKCU "${UNINSTKEY}" "DisplayVersion" "${VERSION}"
  WriteRegStr HKCU "${UNINSTKEY}" "DisplayIcon" "$INSTDIR\${EXE}"
  WriteRegStr HKCU "${UNINSTKEY}" "InstallLocation" "$INSTDIR"
  WriteRegStr HKCU "${UNINSTKEY}" "UninstallString" '"$INSTDIR\Uninstall.exe"'
  WriteRegDWORD HKCU "${UNINSTKEY}" "NoModify" 1
  WriteRegDWORD HKCU "${UNINSTKEY}" "NoRepair" 1
  done:
SectionEnd

Section "Shortcut on the desktop" SecDesktop
  ${If} $Portable == 0
    CreateShortcut "$DESKTOP\${APPNAME}.lnk" "$INSTDIR\${EXE}"
  ${EndIf}
SectionEnd

Section "Download the texts now (needs internet)" SecTexts
  ${If} ${Silent}         ; nobody is there to answer: the program offers the download when it starts
    Return
  ${EndIf}
  DetailPrint "Downloading the texts of ashtadhyayi.com. A window shows the progress."
  ExecWait '"$INSTDIR\${EXE}" --get-data' $0
  ${If} $0 == 0
    DetailPrint "The texts are on this computer."
  ${Else}
    DetailPrint "The texts were not downloaded."
    MessageBox MB_OK|MB_ICONINFORMATION "The texts were not downloaded now. Ashtadhyayi Explorer offers to download them when it starts." /SD IDOK
  ${EndIf}
SectionEnd

!insertmacro MUI_FUNCTION_DESCRIPTION_BEGIN
  !insertmacro MUI_DESCRIPTION_TEXT ${SecProgram} "The program."
  !insertmacro MUI_DESCRIPTION_TEXT ${SecDesktop} "A shortcut to the program on the desktop."
  !insertmacro MUI_DESCRIPTION_TEXT ${SecTexts} "Download the sutras, commentaries, dhatus and dictionaries of ashtadhyayi.com from GitHub now. Without this the program offers the download when it starts."
!insertmacro MUI_FUNCTION_DESCRIPTION_END

Section "Uninstall"
  !insertmacro CLOSED uninstall
  Delete "$DESKTOP\${APPNAME}.lnk"
  RMDir /r "$SMPROGRAMS\${APPNAME}"
  RMDir /r "$INSTDIR\_internal"
  Delete "$INSTDIR\${EXE}"
  Delete "$INSTDIR\nvdaControllerClient*.dll"
  Delete "$INSTDIR\Uninstall.exe"
  ; The downloaded texts can be downloaded again, so they always go.
  RMDir /r "$INSTDIR\data\textdata"
  RMDir /r "$APPDATA\AshtadhyayiExplorer\textdata"
  Delete "$INSTDIR\data\verbindex.bin"
  Delete "$APPDATA\AshtadhyayiExplorer\verbindex.bin"
  Delete "$INSTDIR\data\koshaindex.db"
  Delete "$APPDATA\AshtadhyayiExplorer\koshaindex.db"
  RMDir /r "$INSTDIR\data\vidyut"
  RMDir /r "$INSTDIR\data\cache"
  RMDir /r "$APPDATA\AshtadhyayiExplorer\vidyut"
  MessageBox MB_YESNO|MB_ICONQUESTION "Also remove your settings, bookmarks and study notes?" /SD IDNO IDNO keep
    RMDir /r "$INSTDIR\data"
    RMDir /r "$APPDATA\AshtadhyayiExplorer"
  keep:
  RMDir "$INSTDIR"
  DeleteRegKey HKCU "${UNINSTKEY}"
  DeleteRegKey HKCU "${REGKEY}"
SectionEnd
