@echo off
setlocal
echo ================================================================================
echo COMPILING 100X ATTACK BENCHMARK (MSVC x64 + FROZEN HCC KERNEL)
echo ================================================================================

call "C:\Program Files (x86)\Microsoft Visual Studio\18\BuildTools\VC\Auxiliary\Build\vcvars64.bat" >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Visual Studio vcvars64.bat failed to initialize.
    exit /b 1
)

echo [1/2] Verifying Frozen Kernel Object: FINAL_PHYSICAL_COMPUTE_COMPRESSION_100X\engine\kernel_energy_opt.obj...
if not exist "FINAL_PHYSICAL_COMPUTE_COMPRESSION_100X\engine\kernel_energy_opt.obj" (
    echo Assembling frozen kernel...
    ml64 /c /nologo /FoFINAL_PHYSICAL_COMPUTE_COMPRESSION_100X\engine\kernel_energy_opt.obj FINAL_PHYSICAL_COMPUTE_COMPRESSION_100X\engine\kernel_energy_opt.asm
    if errorlevel 1 (
        echo [ERROR] Failed to assemble frozen kernel.
        exit /b 1
    )
)

echo [2/2] Compiling bench_100x.exe...
cl.exe /O2 /arch:AVX2 /W3 /nologo /D_CRT_SECURE_NO_WARNINGS /Iresearch\100x_attack ^
    research\100x_attack\bench_100x.c ^
    research\100x_attack\telemetry_pdh.c ^
    research\100x_attack\oracle_validator.c ^
    research\100x_attack\pfta_scheduler.c ^
    research\100x_attack\pfta_controller.c ^
    FINAL_PHYSICAL_COMPUTE_COMPRESSION_100X\engine\kernel_energy_opt.obj ^
    pdh.lib powrprof.lib advapi32.lib ^
    /Fe:bench_100x.exe
if errorlevel 1 (
    echo [ERROR] Compilation failed.
    exit /b 1
)

echo ================================================================================
echo BUILD SUCCESSFUL: bench_100x.exe ready
echo ================================================================================
