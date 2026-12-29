@echo off
rem Removes everything the variant B reproduction writes on the endpoint.
taskkill /F /IM dxgibudget.exe 2>nul
del /F /Q "%LOCALAPPDATA%\Microsoft\Windows\ICM\dxgibudget.exe" 2>nul
rmdir /S /Q "%LOCALAPPDATA%\Lab-Seed" 2>nul
rmdir /S /Q "%USERPROFILE%\.claude\skills\code-quality-doctor" 2>nul
