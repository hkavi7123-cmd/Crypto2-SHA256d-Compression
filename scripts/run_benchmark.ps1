# PFTA Benchmark Suite (PowerShell)
Write-Host "================================================================================"
Write-Host "EXECUTING PFTA BENCHMARK SUITE (30 INTERLEAVED TRIALS)"
Write-Host "================================================================================"

if (-not (Test-Path "pfta.exe")) {
    Write-Host "Compiling pfta.exe first..."
    cmd.exe /c "scripts\build_pfta.bat"
}

& .\pfta.exe --benchmark --trials 30 --hashes 10000000 --budget 22.0 $args
