Unicode true
!define APP_VERSION "0.4.0"
!include "MUI2.nsh"
!include "x64.nsh"
!include "WinVer.nsh"
Name "MultiView Vision Annotator"
OutFile "output/MultiView_Vision_Annotator_v0.4.0_Windows_x64_Setup.exe"
InstallDir "$LOCALAPPDATA\Programs\MultiView Vision Annotator"

RequestExecutionLevel user
SetCompressor zlib
!define MUI_ICON "mva.ico"
!define MUI_UNICON "mva.ico"
!define MUI_ABORTWARNING
!define MUI_WELCOMEPAGE_TITLE "Install MultiView Vision Annotator"
!define MUI_WELCOMEPAGE_TEXT "Annotate single-camera and synchronized multi-camera video recordings.$\r$\n$\r$\nEverything needed for offline annotation is included. No Python, Node or GPU setup is required.$\r$\n$\r$\nWindows 10/11 (64-bit). Your saved projects stay separate from the app."
!insertmacro MUI_PAGE_WELCOME
; Fixed per-user install directory, separate from working data.
!insertmacro MUI_PAGE_INSTFILES
!define MUI_FINISHPAGE_RUN "$INSTDIR\MultiViewVisionAnnotator.exe"
!define MUI_FINISHPAGE_RUN_TEXT "Open MultiView Vision Annotator"
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "English"
VIProductVersion "${APP_VERSION}.0"
VIAddVersionKey /LANG=1033 "ProductName" "MultiView Vision Annotator"
VIAddVersionKey /LANG=1033 "FileDescription" "MultiView Vision Annotator offline annotation installer"
VIAddVersionKey /LANG=1033 "FileVersion" "${APP_VERSION}"
VIAddVersionKey /LANG=1033 "LegalCopyright" "MultiView Vision Annotator project"
Function .onInit
  StrCpy $INSTDIR "$LOCALAPPDATA\Programs\MultiView Vision Annotator"
  ${IfNot} ${RunningX64}
    MessageBox MB_ICONSTOP "MultiView Vision Annotator requires 64-bit Windows 10 or 11."
    Abort
  ${EndIf}
  ${IfNot} ${AtLeastWin10}
    MessageBox MB_ICONSTOP "MultiView Vision Annotator requires Windows 10 or 11."
    Abort
  ${EndIf}
  System::Call 'kernel32::OpenMutexW(i 0x100000, i 0, w "Local\PitchStudioAnnotator.Desktop.v2") p.r0'
  ${If} $0 != 0
    System::Call 'kernel32::CloseHandle(p r0)'
    MessageBox MB_ICONEXCLAMATION "Close MultiView Vision Annotator from its taskbar tray icon, then run this installer again. Your projects will be kept."
    Abort
  ${EndIf}
FunctionEnd
Section "MultiView Vision Annotator"
  SetShellVarContext current
  SetOutPath "$INSTDIR"
  ; Remove stale application/runtime assets only, not project storage.
  RMDir /r "$INSTDIR\app"
  RMDir /r "$INSTDIR\runtime"
  RMDir /r "$INSTDIR\licenses"
  File /r "payload\*"
  WriteUninstaller "$INSTDIR\Uninstall.exe"
  CreateDirectory "$SMPROGRAMS\MultiView Vision Annotator"
  CreateShortcut "$SMPROGRAMS\MultiView Vision Annotator\MultiView Vision Annotator.lnk" "$INSTDIR\MultiViewVisionAnnotator.exe"
  CreateShortcut "$DESKTOP\MultiView Vision Annotator.lnk" "$INSTDIR\MultiViewVisionAnnotator.exe"
  WriteRegStr HKCU "Software\MultiView Vision Annotator" "InstallDir" "$INSTDIR"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\MultiView Vision Annotator" "DisplayName" "MultiView Vision Annotator"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\MultiView Vision Annotator" "UninstallString" '"$INSTDIR\Uninstall.exe"'
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\MultiView Vision Annotator" "DisplayVersion" "${APP_VERSION}"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\MultiView Vision Annotator" "DisplayIcon" "$INSTDIR\MultiViewVisionAnnotator.exe"
  WriteRegDWORD HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\MultiView Vision Annotator" "NoModify" 1
  WriteRegDWORD HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\MultiView Vision Annotator" "NoRepair" 1
SectionEnd
Function un.onInit
  System::Call 'kernel32::OpenMutexW(i 0x100000, i 0, w "Local\PitchStudioAnnotator.Desktop.v2") p.r0'
  ${If} $0 != 0
    System::Call 'kernel32::CloseHandle(p r0)'
    MessageBox MB_ICONEXCLAMATION "Close MultiView Vision Annotator from its taskbar tray icon before uninstalling."
    Abort
  ${EndIf}
FunctionEnd
Section "Uninstall"
  SetShellVarContext current
  Delete "$DESKTOP\MultiView Vision Annotator.lnk"
  Delete "$SMPROGRAMS\MultiView Vision Annotator\MultiView Vision Annotator.lnk"
  RMDir "$SMPROGRAMS\MultiView Vision Annotator"
  RMDir /r "$INSTDIR\app"
  RMDir /r "$INSTDIR\runtime"
  RMDir /r "$INSTDIR\licenses"
  Delete "$INSTDIR\MultiViewVisionAnnotator.exe"
  Delete "$INSTDIR\START-HERE.txt"
  Delete "$INSTDIR\build-manifest.json"
  Delete "$INSTDIR\Uninstall.exe"
  RMDir "$INSTDIR"
  DeleteRegKey HKCU "Software\MultiView Vision Annotator"
  DeleteRegKey HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\MultiView Vision Annotator"
  ; Deliberately preserve $LOCALAPPDATA\PitchStudio Annotator (all user data).
SectionEnd
