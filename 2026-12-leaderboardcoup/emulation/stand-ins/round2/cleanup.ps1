# Undo round 2. Deletes only files that carry the lab marker or that the stand-ins created.
$src = 'C:\Users\Public\lbc-r2'
if (Test-Path "$src\hosts.bak") {
    Copy-Item -Force "$src\hosts.bak" 'C:\Windows\System32\drivers\etc\hosts'
    Remove-Item "$src\hosts.bak"
}
foreach ($rel in '.claude\settings.json', '.codex\auth.json', '.codex\config.toml', '.gemini\oauth_creds.json', '.gemini\google_accounts.json') {
    $p = Join-Path $env:USERPROFILE $rel
    if ((Test-Path $p) -and (Select-String -Path $p -Pattern 'LAB-DUMMY' -Quiet)) { Remove-Item -Force $p }
}
Remove-Item -Recurse -Force "$env:USERPROFILE\lbc-r2-repo" -ErrorAction SilentlyContinue
Remove-Item -Force "$env:LOCALAPPDATA\Microsoft\Windows\ICM\dxgibudget.exe", "$env:LOCALAPPDATA\Microsoft\Windows\ICM\icmhost.exe" -ErrorAction SilentlyContinue
if (Test-Path 'HKCU:\Software\WinRAR\Libs') {
    $k = Get-Item 'HKCU:\Software\WinRAR\Libs'
    $k.Property | Where-Object { $_ -like 'Stealer_1.0.3_chunk_*' } | ForEach-Object { Remove-ItemProperty 'HKCU:\Software\WinRAR\Libs' -Name $_ }
}
"cleanup done; chunk values left: $(((Get-Item 'HKCU:\Software\WinRAR\Libs' -ErrorAction SilentlyContinue).Property | Measure-Object).Count)"
