# PFTA Runner Script (PowerShell)
Write-Host "================================================================================"
Write-Host "EXECUTING PFTA DYNAMIC SEARCH CONTROLLER"
Write-Host "================================================================================"

if (-not (Test-Path "pfta.exe")) {
    Write-Host "Compiling pfta.exe first..."
    cmd.exe /c "scripts\build_pfta.bat"
}

& .\pfta.exe --pfta --hashes 20000000 --budget 22.0 $args
