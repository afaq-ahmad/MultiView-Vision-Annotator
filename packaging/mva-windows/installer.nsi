Unicode true
!include "MUI2.nsh"
!include "x64.nsh"
!include "WinVer.nsh"
!define VERSION "0.3.0"
Name "MultiView Vision Annotator"
OutFile "..\..\deliverables\windows\MVA_v${VERSION}_Windows_x64_Setup.exe"
InstallDir "$LOCALAPPDATA\Programs\MultiView Vision Annotator"
RequestExecutionLevel user
SetCompressor lzma
!define MUI_ICON "..\..\assets\mva.ico"
!define MUI_UNICON "..\..\assets\mva.ico"
!define MUI_ABORTWARNING
!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "English"
VIProductVersion "${VERSION}.0"
VIAddVersionKey /LANG=1033 "ProductName" "MultiView Vision Annotator"
VIAddVersionKey /LANG=1033 "FileVersion" "${VERSION}"
Function .onInit
  ; Fixed per-user app path, separate from user annotation data.
  StrCpy $INSTDIR "$LOCALAPPDATA\Programs\MultiView Vision Annotator"
  ${IfNot} ${RunningX64}
    MessageBox MB_ICONSTOP "64-bit Windows required."
    Abort
  ${EndIf}
  ${IfNot} ${AtLeastWin10}
    MessageBox MB_ICONSTOP "Windows 10 or newer required."
    Abort
  ${EndIf}
FunctionEnd
Section "Install"
  SetShellVarContext current
  SetOutPath "$INSTDIR"
  File /r "..\..\deliverables\windows\MultiViewVisionAnnotator\*"
  WriteUninstaller "$INSTDIR\Uninstall.exe"
  CreateDirectory "$SMPROGRAMS\MultiView Vision Annotator"
  CreateShortcut "$SMPROGRAMS\MultiView Vision Annotator\MultiView Vision Annotator.lnk" "$INSTDIR\MultiViewVisionAnnotator.exe"
  CreateShortcut "$DESKTOP\MultiView Vision Annotator.lnk" "$INSTDIR\MultiViewVisionAnnotator.exe"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\MVA" "DisplayName" "MultiView Vision Annotator"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\MVA" "DisplayVersion" "${VERSION}"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\MVA" "UninstallString" '"$INSTDIR\Uninstall.exe"'
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\MVA" "DisplayIcon" "$INSTDIR\MultiViewVisionAnnotator.exe"
SectionEnd
Section "Uninstall"
  SetShellVarContext current
  Delete "$DESKTOP\MultiView Vision Annotator.lnk"
  Delete "$SMPROGRAMS\MultiView Vision Annotator\MultiView Vision Annotator.lnk"
  RMDir "$SMPROGRAMS\MultiView Vision Annotator"
  DeleteRegKey HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\MVA"
  ; Installer owns the fixed application directory; legacy and current project data reside separately.
  Delete "$INSTDIR\MultiViewVisionAnnotator.exe"
  Delete "$INSTDIR\LICENSE"
  Delete "$INSTDIR\README.md"
  Delete "$INSTDIR\PITCH_WINDOWS.md"
  Delete "$INSTDIR\SHADCN-LICENSE.md"
  Delete "$INSTDIR\UPSTREAM-README.md"
  RMDir /r "$INSTDIR\_internal"
  RMDir /r "$INSTDIR\THIRD-PARTY-NOTICES"
  RMDir /r "$INSTDIR\UPSTREAM-THIRD-PARTY"
  Delete "$INSTDIR\Uninstall.exe"
  RMDir "$INSTDIR"
SectionEnd
