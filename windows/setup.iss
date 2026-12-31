; Installer for one user, no administrator needed (Inno Setup)
[Setup]
AppId={{7B0C0E0E-6B7A-4B39-9C4B-6E8D8C2F41A7}
AppName=Vietnamese Path
AppVersion={#V}
AppPublisher=Phùng Quang Hưng
AppPublisherURL=https://pureeye.art/software/vietnamese-path
DefaultDirName={localappdata}\Programs\Vietnamese Path
DisableProgramGroupPage=yes
DisableDirPage=yes
PrivilegesRequired=lowest
OutputDir=out
OutputBaseFilename=Vietnamese-Path-Setup
SetupIconFile=icon.ico
UninstallDisplayIcon={app}\Vietnamese Path.exe
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
[Languages]
Name: "en"; MessagesFile: "compiler:Default.isl"
[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"
[Files]
Source: "out\Vietnamese-Path.exe"; DestDir: "{app}"; DestName: "Vietnamese Path.exe"; Flags: ignoreversion
[Icons]
Name: "{autoprograms}\Vietnamese Path"; Filename: "{app}\Vietnamese Path.exe"
Name: "{autodesktop}\Vietnamese Path"; Filename: "{app}\Vietnamese Path.exe"; Tasks: desktopicon
[Run]
Filename: "{app}\Vietnamese Path.exe"; Description: "{cm:LaunchProgram,Vietnamese Path}"; Flags: nowait postinstall skipifsilent
