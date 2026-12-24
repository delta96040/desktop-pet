; The Windows installer. Inno Setup 6: ISCC /DVersion=0.1.0 packaging\windows.iss
; Installs for one person, so it never asks for an administrator password.
#ifndef Version
  #error Pass /DVersion=
#endif
[Setup]
; Never change AppId: updates find the installed copy by it
AppId={{7B0B4E0C-6B52-4C0E-9C5B-2B6C6E2F5A41}
AppName=AnyPets
AppVersion={#Version}
AppVerName=AnyPets {#Version}
AppPublisher=The AnyPets contributors
AppPublisherURL=https://github.com/delta96040/desktop-pet
DefaultDirName={localappdata}\Programs\AnyPets
DisableDirPage=yes
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0.17763
OutputDir=..\dist
OutputBaseFilename=AnyPets-{#Version}-Setup
SetupIconFile=AnyPets.ico
UninstallDisplayIcon={app}\AnyPets.exe
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
ChangesAssociations=yes
ChangesEnvironment=yes
CloseApplications=yes
RestartApplications=no

[Tasks]
Name: command; Description: "Add the ""pet"" command, for people who use a terminal"; Flags: unchecked

[InstallDelete]
; Old program files only. Pets and settings live in {localappdata}\AnyPets and are never touched
Type: filesandordirs; Name: "{app}\_internal"

[Files]
Source: "..\dist\AnyPets\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion

[Icons]
Name: "{autoprograms}\AnyPets"; Filename: "{app}\AnyPets.exe"

[Registry]
Root: HKCU; Subkey: "Software\Classes\.petpack"; ValueType: string; ValueData: "AnyPets.petpack"; Flags: uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\AnyPets.petpack"; ValueType: string; ValueData: "AnyPets pet"; Flags: uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\AnyPets.petpack\DefaultIcon"; ValueType: string; ValueData: "{app}\AnyPets.exe,0"
Root: HKCU; Subkey: "Software\Classes\AnyPets.petpack\shell\open\command"; ValueType: string; ValueData: """{app}\AnyPets.exe"" ""%1"""
; Written by the app's own "Start with Windows" switch; only taken away here
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueName: "AnyPets"; ValueType: none; Flags: uninsdeletevalue

[Run]
Filename: "{app}\AnyPets.exe"; Description: "Open AnyPets"; Flags: nowait postinstall skipifsilent

[Code]
function OldPath(): String;
begin
  if not RegQueryStringValue(HKCU, 'Environment', 'Path', Result) then Result := '';
end;

{ Position of our folder in the user's own Path, as a whole entry, or 0 }
function Place(Path: String): Integer;
begin
  Result := Pos(';' + Lowercase(ExpandConstant('{app}')) + ';', ';' + Lowercase(Path) + ';');
end;

procedure CurStepChanged(Step: TSetupStep);
var Path: String;
begin
  if (Step <> ssPostInstall) or not WizardIsTaskSelected('command') then exit;
  Path := OldPath();
  if Place(Path) > 0 then exit;
  if (Path <> '') and (Path[Length(Path)] <> ';') then Path := Path + ';';
  RegWriteExpandStringValue(HKCU, 'Environment', 'Path', Path + ExpandConstant('{app}'));
end;

procedure CurUninstallStepChanged(Step: TUninstallStep);
var Path: String; At: Integer;
begin
  if Step <> usPostUninstall then exit;
  Path := OldPath();
  At := Place(Path);
  if At = 0 then exit;
  { also takes the ; that joined it to its neighbour }
  if At > 1 then Delete(Path, At - 1, Length(ExpandConstant('{app}')) + 1)
  else Delete(Path, At, Length(ExpandConstant('{app}')) + 1);
  RegWriteExpandStringValue(HKCU, 'Environment', 'Path', Path);
end;
