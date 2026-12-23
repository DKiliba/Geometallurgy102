; DANALYTICA Windows Installer (Python-based release ZIP)
; For standalone (no Python): use danalytica_standalone.iss after BUILD_DANALYTICA_STANDALONE.ps1

#define MyAppName "DANALYTICA"
#define MyAppVersion "1.0.0"
#define MyAppPublisher "DANALYTICA"
#define MyAppSupport "danfordkiliba@gmail.com"

[Setup]
AppId={{A1B2C3D4-E5F6-7890-ABCD-EF1234567890}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppSupportURL=mailto:{#MyAppSupport}
SetupIconFile=..\assets\danalytica.ico
UninstallDisplayIcon={app}\assets\danalytica.ico
DefaultDirName={autopf}\{#MyAppName}
DefaultGroupName={#MyAppName}
OutputDir=..\dist
OutputBaseFilename=DANALYTICA_Setup
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=admin

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "Create a &desktop shortcut"; GroupDescription: "Additional icons:"; Flags: checked

[Files]
Source: "..\*"; DestDir: "{app}"; Excludes: ".venv\*;backups\*;release\*;dist\*;build\*;*.zip;*.db"; Flags: ignoreversion recursesubdirs

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\START_DANALYTICA.bat"; IconFilename: "{app}\assets\danalytica.ico"; WorkingDir: "{app}"
Name: "{group}\Install / Repair"; Filename: "{app}\INSTALL_DANALYTICA.bat"; WorkingDir: "{app}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\START_DANALYTICA.bat"; IconFilename: "{app}\assets\danalytica.ico"; WorkingDir: "{app}"; Tasks: desktopicon
Name: "{group}\Contact Support"; Filename: "mailto:{#MyAppSupport}"

[Run]
Filename: "{app}\INSTALL_DANALYTICA.bat"; Description: "Run first-time setup"; Flags: postinstall

[Messages]
WelcomeLabel2=This will install {#MyAppName} on your computer.%n%nSupport: {#MyAppSupport}
