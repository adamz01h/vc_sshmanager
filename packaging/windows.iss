#ifndef ApplicationVersion
  #define ApplicationVersion "0.1.2"
#endif

[Setup]
AppId={{D38B65F8-336C-4F56-941A-29E6AD1B572B}
AppName=SSH Manager
AppVersion={#ApplicationVersion}
DefaultDirName={localappdata}\Programs\SSH Manager
DefaultGroupName=SSH Manager
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir=..\dist\installer
OutputBaseFilename=SSHManager-Setup-{#ApplicationVersion}-windows-x64
SetupIconFile=..\build\terminal.ico
UninstallDisplayIcon={app}\SSHManager.exe
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
CloseApplications=yes

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; Flags: unchecked

[Files]
Source: "..\LICENSE"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\dist\SSHManager\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\SSH Manager"; Filename: "{app}\SSHManager.exe"
Name: "{autodesktop}\SSH Manager"; Filename: "{app}\SSHManager.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\SSHManager.exe"; Description: "Open SSH Manager"; Flags: nowait postinstall skipifsilent
