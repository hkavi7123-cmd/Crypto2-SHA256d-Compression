# Full PFTA Validation & Exactness Gate Suite (PowerShell)
Write-Host "================================================================================"
Write-Host "EXECUTING FULL PFTA VALIDATION & EXACTNESS GATE SUITE"
Write-Host "================================================================================"

if (-not (Test-Path "pfta.exe")) {
    Write-Host "Compiling executables..."
    cmd.exe /c "scripts\build_pfta.bat"
}

Write-Host "`n[1/6] Running test_ref.exe (Reference Oracle Unit Tests)..."
& .\test_ref.exe
if ($LASTEXITCODE -ne 0) { throw "test_ref failed" }

Write-Host "`n[2/6] Running test_hcc.exe (HCC Kernel Adapter Unit Tests)..."
& .\test_hcc.exe
if ($LASTEXITCODE -ne 0) { throw "test_hcc failed" }

Write-Host "`n[3/6] Running test_sched.exe (Thread-Safe Nonce Scheduler Tests)..."
& .\test_sched.exe
if ($LASTEXITCODE -ne 0) { throw "test_sched failed" }

Write-Host "`n[4/6] Running test_power.exe (Power Controller State Machine Tests)..."
& .\test_power.exe
if ($LASTEXITCODE -ne 0) { throw "test_power failed" }

Write-Host "`n[5/6] Running test_telem.exe (Hardware RAPL Telemetry Tests)..."
& .\test_telem.exe
if ($LASTEXITCODE -ne 0) { throw "test_telem failed" }

Write-Host "`n[6/6] Running pfta.exe --verify (100,000+ Vector Cryptographic Gate)..."
& .\pfta.exe --verify
if ($LASTEXITCODE -ne 0) { throw "pfta --verify failed" }

Write-Host "`n================================================================================"
Write-Host "ALL VALIDATION GATES PASSED (FP=0, FN=0, MISMATCHES=0)"
Write-Host "================================================================================"
