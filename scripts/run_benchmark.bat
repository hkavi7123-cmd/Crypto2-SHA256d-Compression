@echo off
setlocal
echo ================================================================================
echo EXECUTING PFTA BENCHMARK SUITE (30 INTERLEAVED TRIALS)
echo ================================================================================

if not exist pfta.exe (
    echo Compiling pfta.exe first...
    call scripts\build_pfta.bat
)

pfta.exe --benchmark --trials 30 --hashes 10000000 --budget 22.0 %*
