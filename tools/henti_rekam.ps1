# Hentikan semua proses python (rekam, pemantau) yang baris perintahnya memuat ID rekaman, termasuk bagian
# _lanjut yang dibuka penyambung otomatis. Pemakaian (Command Prompt):
#   powershell -NoProfile -ExecutionPolicy Bypass -File tools\henti_rekam.ps1 K05_SWU_1212_1
param([Parameter(Mandatory = $true)][string]$Id)
$p = Get-CimInstance Win32_Process -Filter "Name='python.exe'" | Where-Object { $_.CommandLine -match [regex]::Escape($Id) }
foreach ($x in $p) { Stop-Process -Id $x.ProcessId -Force; Write-Output ("dihentikan PID {0}" -f $x.ProcessId) }
if (-not $p) { Write-Output "tidak ada proses dengan ID $Id" }
$j = Get-Date -Format "HH:mm:ss"
Write-Output "jam $j"
