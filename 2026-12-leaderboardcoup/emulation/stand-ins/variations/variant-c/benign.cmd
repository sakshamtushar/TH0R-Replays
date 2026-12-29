@echo off
rem Normal admin activity. The first task points into ProgramData, as many vendor updaters do.
mkdir C:\ProgramData\LabVendor
copy /y C:\Windows\System32\whoami.exe C:\ProgramData\LabVendor\update.exe >nul
C:\ProgramData\LabVendor\update.exe >nul
schtasks /create /f /sc daily /st 04:00 /tn LabVendorUpdate /tr C:\ProgramData\LabVendor\update.exe
schtasks /create /f /sc daily /st 04:05 /tn LabCleanup /tr C:\Windows\System32\cleanmgr.exe
powershell -NoProfile -Command "Get-ExecutionPolicy; Get-Service WinDefend | Select-Object Status"
schtasks /delete /f /tn LabVendorUpdate
schtasks /delete /f /tn LabCleanup
rmdir /s /q C:\ProgramData\LabVendor
