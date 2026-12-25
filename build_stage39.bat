@echo off
setlocal
call "C:\Program Files (x86)\Microsoft Visual Studio\18\BuildTools\VC\Auxiliary\Build\vcvars64.bat" >nul 2>&1
echo [1/1] Compiling stage39_miner_engine.dll...
cl.exe /O2 /LD /W3 /nologo /I. /Isrc\pfta src\stage39\stage39_miner_engine.c src\pfta\reference_sha256d.c kernel_energy_opt.obj kernel_shani_2way.obj kernel_sha_4way_A.obj kernel_sha_4way_B.obj /Fe:src\stage39\stage39_miner_engine.dll
if %ERRORLEVEL% EQU 0 (
    echo ================================================================================
    echo BUILD STATUS: PASS - stage39_miner_engine.dll built successfully
    echo ================================================================================
) else (
    echo ================================================================================
    echo BUILD STATUS: FAIL - Error %ERRORLEVEL%
    echo ================================================================================
)
