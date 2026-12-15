; QuantumAI Arena — Windows installer (Inno Setup 6.3+)
;
; Built by CI (.github/workflows/release.yml) from the assembled game folder:
;   ISCC /DSrc=<game folder> /DAppVersion=1.2.3 /DNumVersion=1.2.3.0 /DOutDir=<dir> installer\QuantumAI-Arena.iss
;
; Per-user install (no admin prompt) into %LOCALAPPDATA%\Programs\QuantumAI Arena:
; the game writes saves, controller settings, imported fighters and its roster
; into its own folder, which Program Files would not allow.
;
; Updating = running a newer setup over the top. Saves (save\config.ini), imported
; fighters and stages, and the import\ folder are kept; the game re-applies
; imported fighters to the roster on its next start. Uninstall removes the game
; files and shortcuts but leaves imported fighters and saves in place.

#ifndef Src
  #define Src "..\dist\QuantumAI-Arena-Windows"
#endif
#ifndef AppVersion
  #define AppVersion "dev"
#endif
#ifndef NumVersion
  #define NumVersion "0.0.0.0"
#endif
#ifndef OutDir
  #define OutDir "..\dist"
#endif

#define AppName "QuantumAI Arena"
#define AppExe  "QuantumAI_Arena.exe"

[Setup]
; Keep AppId fixed forever: it is how Windows recognises updates of the same game.
AppId={{9966CA77-2B7C-41E3-8A33-50701C8FEF59}
AppName={#AppName}
AppVersion={#AppVersion}
AppVerName={#AppName} {#AppVersion}
AppPublisher=QuantumAI
AppPublisherURL=https://quantumai.computer
AppSupportURL=https://quantumai.computer
AppCopyright=(c) 2022-2026 QuantumAI. Inspired by Ikemen GO - QuantumAI Arena
VersionInfoVersion={#NumVersion}
DefaultDirName={localappdata}\Programs\{#AppName}
DefaultGroupName={#AppName}
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir={#OutDir}
OutputBaseFilename=QuantumAI-Arena-Setup
SetupIconFile=..\branding\QuantumAI_Arena.ico
UninstallDisplayIcon={app}\{#AppExe}
UninstallDisplayName={#AppName}
WizardStyle=modern
WizardImageFile=wizard-164.bmp,wizard-205.bmp,wizard-246.bmp,wizard-328.bmp
WizardSmallImageFile=small-55.bmp,small-69.bmp,small-83.bmp,small-110.bmp
LicenseFile=..\LICENSE
Compression=lzma2/max
SolidCompression=yes
; close a running game before updating it
CloseApplications=yes
RestartApplications=no

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "Create a &desktop shortcut"; GroupDescription: "Shortcuts:"

[Dirs]
Name: "{app}\import"
Name: "{app}\save"

[Files]
; everything except the settings file, which must survive updates
Source: "{#Src}\*"; DestDir: "{app}"; Excludes: "\save\config.ini,\QuantumAI-Arena.bat"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "{#Src}\save\config.ini"; DestDir: "{app}\save"; Flags: onlyifdoesntexist uninsneveruninstall

[INI]
; A config.ini kept from an earlier install must still point at the Arena screenpack
Filename: "{app}\save\config.ini"; Section: "Config"; Key: "Motif"; String: "data/arena/system.def"
; and must not preload the next opponent during a match (painted fighters are too big for three at once)
Filename: "{app}\save\config.ini"; Section: "Config"; Key: "TurnsLoading"; String: "0"

[Icons]
Name: "{autoprograms}\{#AppName}"; Filename: "{app}\{#AppExe}"; WorkingDir: "{app}"; IconFilename: "{app}\{#AppExe}"; Comment: "Play QuantumAI Arena"
Name: "{autoprograms}\{#AppName} - Add Fighters folder"; Filename: "{app}\import"; Comment: "Drop MUGEN character or stage zips here, then start the game"
Name: "{autoprograms}\Uninstall {#AppName}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppExe}"; WorkingDir: "{app}"; IconFilename: "{app}\{#AppExe}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#AppExe}"; WorkingDir: "{app}"; Description: "Play {#AppName} now"; Flags: postinstall nowait skipifsilent

[UninstallDelete]
; engine-generated logs only; saves and imported fighters are left alone
Type: filesandordirs; Name: "{app}\save\logs"
