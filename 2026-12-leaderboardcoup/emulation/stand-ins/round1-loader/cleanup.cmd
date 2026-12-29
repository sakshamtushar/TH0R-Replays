@echo off
rem Undo variant C. Only touches what the stand-in creates; C:\ProgramData\Microsoft\Windows is a real folder and is never touched.
powershell -NoProfile -Command "Get-Process RuntimeBroker -ErrorAction SilentlyContinue | Where-Object Path -like 'C:\ProgramData\*' | Stop-Process -Force"
schtasks /delete /f /tn MicrosoftUpdaterMachineCore
reg delete HKCU\Software\Microsoft\EventSystem /v System /f
attrib -h -s C:\ProgramData\Windows
attrib -h -s C:\ProgramData\Windows\Microsoft
attrib -h -s C:\ProgramData\Windows\Microsoft\RuntimeBroker.exe
del /f /q C:\ProgramData\Windows\Microsoft\RuntimeBroker.exe
rmdir C:\ProgramData\Windows\Microsoft
rmdir C:\ProgramData\Windows
