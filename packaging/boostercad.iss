; Inno Setup 6 script: installs the PyInstaller build (packaging\build_installer.bat runs both steps).
; Per-user install by default (no administrator rights needed); the wizard offers "all users" as well.
#define AppName "BoosterCAD Studio"
#define AppVersion "2026.12.12"
#ifndef DistDir
  #define DistDir "..\build\dist\BoosterCAD"
#endif
#ifndef OutDir
  #define OutDir "..\build\installer"
#endif

[Setup]
AppId={{567E22E7-40B7-4977-BFA4-A94B06F6864C}
AppName={#AppName}
AppVersion={#AppVersion}
AppVerName={#AppName} {#AppVersion}
AppPublisher=BoosterCAD
DefaultDirName={autopf}\BoosterCAD Studio
DefaultGroupName=BoosterCAD Studio
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir={#OutDir}
OutputBaseFilename=BoosterCAD_Studio_Setup_{#AppVersion}
SetupIconFile=boostercad.ico
UninstallDisplayIcon={app}\BoosterCAD.exe
UninstallDisplayName={#AppName}
Compression=lzma2
SolidCompression=yes
WizardStyle=modern

[Tasks]
Name: "desktopicon"; Description: "Create a &desktop shortcut"; GroupDescription: "Additional shortcuts:"

[Files]
Source: "{#DistDir}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "..\pumps\Pump_1_extracted.step"; DestDir: "{app}\samples"; Flags: ignoreversion
Source: "..\README.md"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\{#AppName}"; Filename: "{app}\BoosterCAD.exe"; WorkingDir: "{userdocs}"
Name: "{group}\Sample pump (STEP)"; Filename: "{app}\samples"
Name: "{group}\Uninstall {#AppName}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\BoosterCAD.exe"; WorkingDir: "{userdocs}"; Tasks: desktopicon

[Run]
Filename: "{app}\BoosterCAD.exe"; Description: "Start {#AppName}"; Flags: nowait postinstall skipifsilent
