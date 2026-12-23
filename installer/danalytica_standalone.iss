; DANALYTICA Standalone Installer — bundles dist\DANALYTICA from PyInstaller build
; Run BUILD_DANALYTICA_STANDALONE.ps1 first, then compile this script in Inno Setup.

#define MyAppName "DANALYTICA"
#define MyAppVersion "1.0.0"
#define MyAppPublisher "DANALYTICA"
#define MyAppURL "http://localhost:5000"
#define MyAppSupport "danfordkiliba@gmail.com"

[Setup]
AppId={{B2C3D4E5-F6A7-8901-BCDE-F23456789012}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppSupportURL=mailto:{#MyAppSupport}
AppUpdatesURL=mailto:{#MyAppSupport}
AppCopyright=Copyright (C) 2026 DANALYTICA
DefaultDirName={autopf}\{#MyAppName}
DefaultGroupName={#MyAppName}
OutputDir=..\dist
OutputBaseFilename=DANALYTICA_Setup_Standalone
SetupIconFile=..\assets\danalytica.ico
UninstallDisplayIcon={app}\DANALYTICA.exe
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=admin
ArchitecturesInstallIn64BitMode=x64

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "Create a &desktop shortcut"; GroupDescription: "Additional icons:"; Flags: checked

[Files]
Source: "..\dist\DANALYTICA\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\DANALYTICA.exe"; IconFilename: "{app}\_internal\assets\danalytica.ico"; WorkingDir: "{app}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\DANALYTICA.exe"; IconFilename: "{app}\_internal\assets\danalytica.ico"; WorkingDir: "{app}"; Tasks: desktopicon
Name: "{group}\Contact Support"; Filename: "mailto:{#MyAppSupport}"

[Run]
Filename: "{app}\DANALYTICA.exe"; Description: "Launch {#MyAppName}"; Flags: postinstall nowait skipifsilent

[Messages]
SetupAppTitle=Install {#MyAppName}
WelcomeLabel2=This will install {#MyAppName} on your computer.%n%nNo Python installation is required.%n%nSupport: {#MyAppSupport}
