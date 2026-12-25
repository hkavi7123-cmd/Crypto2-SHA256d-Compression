@echo off
setlocal
echo ================================================================================
echo EXECUTING FULL PFTA VALIDATION AND EXACTNESS GATE SUITE
echo ================================================================================

if not exist pfta.exe (
    echo Compiling executables...
    call scripts\build_pfta.bat
)

echo [1/6] Running test_ref.exe (Reference Oracle Unit Tests)...
test_ref.exe
if errorlevel 1 goto fail

echo [2/6] Running test_hcc.exe (HCC Kernel Adapter Unit Tests)...
test_hcc.exe
if errorlevel 1 goto fail

echo [3/6] Running test_sched.exe (Thread-Safe Nonce Scheduler Tests)...
test_sched.exe
if errorlevel 1 goto fail

echo [4/6] Running test_power.exe (Power Controller State Machine Tests)...
test_power.exe
if errorlevel 1 goto fail

echo [5/6] Running test_telem.exe (Hardware RAPL Telemetry Tests)...
test_telem.exe
if errorlevel 1 goto fail

echo [6/6] Running pfta.exe --verify (100,000+ Vector Cryptographic Gate)...
pfta.exe --verify
if errorlevel 1 goto fail

echo ================================================================================
echo ALL VALIDATION GATES PASSED (FP=0, FN=0, MISMATCHES=0)
echo ================================================================================
exit /b 0

:fail
echo ================================================================================
echo [FATAL ERROR] ONE OR MORE VALIDATION TESTS FAILED
echo ================================================================================
exit /b 1
