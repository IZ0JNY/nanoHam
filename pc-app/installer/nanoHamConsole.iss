; nanoHam Console — Windows installer (Inno Setup 6). Built by .github/workflows/pc-app-windows.yml:
;   iscc /DAppVersion=0.3.2 installer\nanoHamConsole.iss      (expects dist\nanoHamConsole.exe)
; Per-user install (no administrator rights), Start menu and optional Desktop shortcut, uninstaller.
; The settings in %APPDATA%\nanoHamConsole are kept on uninstall.

#ifndef AppVersion
  #define AppVersion "0.0.0"
#endif

[Setup]
AppId={{6C3B0E52-8F4D-4C1E-9B1A-4E1F2A7D9C31}
AppName=nanoHam Console
AppVersion={#AppVersion}
AppVerName=nanoHam Console {#AppVersion}
AppPublisher=Ivan De Cesaris IZ0JNY
AppPublisherURL=https://www.iz0jny.it/nanoham/
AppSupportURL=https://github.com/IZ0JNY/nanoHam
DefaultDirName={localappdata}\Programs\nanoHam Console
DefaultGroupName=nanoHam Console
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
OutputDir=..\dist
OutputBaseFilename=nanoHamConsole-Setup-{#AppVersion}
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
UsePreviousAppDir=no
UninstallDisplayIcon={app}\nanoHamConsole.exe
SetupIconFile=..\nanoham_pc\assets\nanoham.ico
; tells Explorer to redraw icons at the end, so shortcuts show the new icon and not the cached one
ChangesAssociations=yes

[Languages]
Name: "italian"; MessagesFile: "compiler:Languages\Italian.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[Files]
Source: "..\dist\nanoHamConsole.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\nanoham_pc\assets\nanoham.ico"; DestDir: "{app}"; DestName: "nanoHamConsole.ico"; Flags: ignoreversion
Source: "..\README.md"; DestDir: "{app}"; DestName: "LEGGIMI.md"; Flags: ignoreversion

[InstallDelete]
; up to 0.4.0 the program was called «NanoHam PC»: same AppId, so this install replaces it
Type: files; Name: "{localappdata}\Programs\NanoHam PC\NanoHamPC.exe"
Type: files; Name: "{localappdata}\Programs\NanoHam PC\LEGGIMI.md"
Type: dirifempty; Name: "{localappdata}\Programs\NanoHam PC"
Type: files; Name: "{autoprograms}\NanoHam PC.lnk"
Type: files; Name: "{autoprograms}\NanoHam PC\*.lnk"
Type: dirifempty; Name: "{autoprograms}\NanoHam PC"
Type: files; Name: "{autodesktop}\NanoHam PC.lnk"

[Icons]
Name: "{group}\nanoHam Console"; Filename: "{app}\nanoHamConsole.exe"; IconFilename: "{app}\nanoHamConsole.ico"
Name: "{group}\{cm:UninstallProgram,nanoHam Console}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\nanoHam Console"; Filename: "{app}\nanoHamConsole.exe"; IconFilename: "{app}\nanoHamConsole.ico"; Tasks: desktopicon

[Run]
; refreshes the Windows icon cache (an icon already seen for nanoHamConsole.exe stays otherwise)
Filename: "{sys}\ie4uinit.exe"; Parameters: "-show"; Flags: runhidden skipifdoesntexist
Filename: "{app}\nanoHamConsole.exe"; Description: "{cm:LaunchProgram,nanoHam Console}"; Flags: nowait postinstall skipifsilent
