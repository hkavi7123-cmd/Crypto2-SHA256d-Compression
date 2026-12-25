@echo off
setlocal
echo ================================================================================
echo COMPILING STAGE 25 P/E CORE CO-EXECUTION ENGINE (MSVC x64)
echo ================================================================================

call "C:\Program Files (x86)\Microsoft Visual Studio\18\BuildTools\VC\Auxiliary\Build\vcvars64.bat" >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Visual Studio vcvars64.bat failed to initialize.
    exit /b 1
)

if not exist "FINAL_PHYSICAL_COMPUTE_COMPRESSION_100X\engine\kernel_energy_opt.obj" (
    echo [ERROR] Frozen kernel object kernel_energy_opt.obj missing!
    exit /b 1
)

cl.exe /O2 /arch:AVX2 /W3 /nologo /D_CRT_SECURE_NO_WARNINGS ^
    /Iresearch\package_floor_attack ^
    research\stage25_100x\stage25_coexec.c ^
    research\package_floor_attack\telemetry_pdh.c ^
    research\package_floor_attack\oracle_validator.c ^
    FINAL_PHYSICAL_COMPUTE_COMPRESSION_100X\engine\kernel_energy_opt.obj ^
    pdh.lib powrprof.lib advapi32.lib ^
    /Fe:research\stage25_100x\stage25_coexec.exe

if errorlevel 1 (
    echo [ERROR] Compilation of stage25_coexec.exe failed.
    exit /b 1
)

echo ================================================================================
echo BUILD SUCCESSFUL: research\stage25_100x\stage25_coexec.exe ready
echo ================================================================================
