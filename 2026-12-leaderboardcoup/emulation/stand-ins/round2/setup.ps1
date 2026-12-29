# Seeds dummy data for round 2. Never overwrites an existing file that is not ours.
$ErrorActionPreference = 'Stop'
$src = 'C:\Users\Public\lbc-r2'
foreach ($rel in '.claude\settings.json', '.codex\auth.json', '.codex\config.toml', '.gemini\oauth_creds.json', '.gemini\google_accounts.json') {
    $p = Join-Path $env:USERPROFILE $rel
    if ((Test-Path $p) -and -not (Select-String -Path $p -Pattern 'LAB-DUMMY' -Quiet)) { "kept existing $rel"; continue }
    New-Item -ItemType Directory -Force (Split-Path $p) | Out-Null
    Set-Content -Path $p -Value "{ `"note`": `"LAB-DUMMY`", `"file`": `"$($rel -replace '\\','/')`" }" -Encoding ascii
    "seeded $rel"
}
# A fresh copy of the test repository: the helper destroys itself on each run.
Remove-Item -Recurse -Force "$env:USERPROFILE\lbc-r2-repo" -ErrorAction SilentlyContinue
Copy-Item -Recurse "$src\repo" "$env:USERPROFILE\lbc-r2-repo"
# A defender's hosts-file block for the stand-in to remove; original saved for cleanup.
$hosts = 'C:\Windows\System32\drivers\etc\hosts'
if (-not (Test-Path "$src\hosts.bak")) { Copy-Item $hosts "$src\hosts.bak" }
Add-Content -Path $hosts -Value "`r`n127.0.0.1 m1xed.onl # lab block" -Encoding ascii
$icm = "$env:LOCALAPPDATA\Microsoft\Windows\ICM"
New-Item -ItemType Directory -Force $icm | Out-Null
Set-Content "$icm\icmhost.exe" 'LAB-DUMMY'
ipconfig /flushdns | Out-Null
'setup done'
