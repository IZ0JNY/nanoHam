; NanoHam PC — Windows installer (Inno Setup 6). Built by .github/workflows/pc-app-windows.yml:
;   iscc /DAppVersion=0.3.2 installer\NanoHamPC.iss      (expects dist\NanoHamPC.exe)
; Per-user install (no administrator rights), Start menu and optional Desktop shortcut, uninstaller.
; The settings in %APPDATA%\NanoHamPC are kept on uninstall.

#ifndef AppVersion
  #define AppVersion "0.0.0"
#endif

[Setup]
AppId={{6C3B0E52-8F4D-4C1E-9B1A-4E1F2A7D9C31}
AppName=NanoHam PC
AppVersion={#AppVersion}
AppVerName=NanoHam PC {#AppVersion}
AppPublisher=Ivan De Cesaris IZ0JNY
AppPublisherURL=https://www.iz0jny.it/nanoham/
AppSupportURL=https://github.com/IZ0JNY/nanoHam
DefaultDirName={localappdata}\Programs\NanoHam PC
DefaultGroupName=NanoHam PC
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
OutputDir=..\dist
OutputBaseFilename=NanoHamPC-Setup-{#AppVersion}
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
UninstallDisplayIcon={app}\NanoHamPC.exe

[Languages]
Name: "italian"; MessagesFile: "compiler:Languages\Italian.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[Files]
Source: "..\dist\NanoHamPC.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\README.md"; DestDir: "{app}"; DestName: "LEGGIMI.md"; Flags: ignoreversion

[Icons]
Name: "{group}\NanoHam PC"; Filename: "{app}\NanoHamPC.exe"
Name: "{group}\{cm:UninstallProgram,NanoHam PC}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\NanoHam PC"; Filename: "{app}\NanoHamPC.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\NanoHamPC.exe"; Description: "{cm:LaunchProgram,NanoHam PC}"; Flags: nowait postinstall skipifsilent
