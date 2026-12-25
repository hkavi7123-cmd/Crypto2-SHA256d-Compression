@echo off
setlocal
echo ================================================================================
echo EXECUTING PFTA DYNAMIC SEARCH CONTROLLER
echo ================================================================================
if not exist pfta.exe (
    echo Compiling pfta.exe first...
    call scripts\build_pfta.bat
)
pfta.exe --pfta --hashes 20000000 --budget 22.0 %*
