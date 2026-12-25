@echo off
setlocal
echo ================================================================================
echo COMPILING 100X PACKAGE FLOOR BREAKER (MSVC x64 + FROZEN KERNEL)
echo ================================================================================

call "C:\Program Files (x86)\Microsoft Visual Studio\18\BuildTools\VC\Auxiliary\Build\vcvars64.bat" >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Visual Studio vcvars64.bat failed to initialize.
    exit /b 1
)

echo [1/2] Verifying Frozen Kernel Object...
if not exist "FINAL_PHYSICAL_COMPUTE_COMPRESSION_100X\engine\kernel_energy_opt.obj" (
    echo Assembling frozen kernel...
    ml64 /c /nologo /FoFINAL_PHYSICAL_COMPUTE_COMPRESSION_100X\engine\kernel_energy_opt.obj FINAL_PHYSICAL_COMPUTE_COMPRESSION_100X\engine\kernel_energy_opt.asm
    if errorlevel 1 (
        echo [ERROR] Failed to assemble frozen kernel.
        exit /b 1
    )
)

echo [2/2] Compiling floor_breaker.exe...
cl.exe /O2 /arch:AVX2 /W3 /nologo /D_CRT_SECURE_NO_WARNINGS /Iresearch\package_floor_attack ^
    research\package_floor_attack\floor_breaker.c ^
    research\package_floor_attack\telemetry_pdh.c ^
    research\package_floor_attack\oracle_validator.c ^
    research\package_floor_attack\pfta_scheduler.c ^
    FINAL_PHYSICAL_COMPUTE_COMPRESSION_100X\engine\kernel_energy_opt.obj ^
    pdh.lib powrprof.lib advapi32.lib ^
    /Fe:floor_breaker.exe
if errorlevel 1 (
    echo [ERROR] Compilation failed.
    exit /b 1
)

echo ================================================================================
echo BUILD SUCCESSFUL: floor_breaker.exe ready
echo ================================================================================
