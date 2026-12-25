@echo off
setlocal
echo ================================================================================
echo COMPILING PFTA ENGINE (MSVC x64 + MASM ML64)
echo ================================================================================

call "C:\Program Files (x86)\Microsoft Visual Studio\18\BuildTools\VC\Auxiliary\Build\vcvars64.bat" >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Visual Studio vcvars64.bat failed to initialize.
    exit /b 1
)

echo [1/3] Assembling Kernel: kernel_energy_opt.asm...
ml64 /c /nologo FINAL_PHYSICAL_COMPUTE_COMPRESSION_100X\engine\kernel_energy_opt.asm
if errorlevel 1 (
    echo [ERROR] ML64 assembly failed.
    exit /b 1
)

echo [2/3] Compiling PFTA Engine Executable: pfta.exe...
cl.exe /O2 /arch:AVX2 /W3 /nologo /D_CRT_SECURE_NO_WARNINGS /Isrc\pfta ^
    src\pfta\main.c ^
    src\pfta\hcc_interface.c ^
    src\pfta\reference_sha256d.c ^
    src\pfta\cpu_topology.c ^
    src\pfta\telemetry.c ^
    src\pfta\nonce_scheduler.c ^
    src\pfta\power_controller.c ^
    src\pfta\pfta_controller.c ^
    src\pfta\benchmark.c ^
    kernel_energy_opt.obj ^
    pdh.lib powrprof.lib advapi32.lib ^
    /Fe:pfta.exe
if errorlevel 1 (
    echo [ERROR] Compilation of pfta.exe failed.
    exit /b 1
)

echo [3/3] Compiling Test Suite Executables...
cl.exe /O2 /nologo /D_CRT_SECURE_NO_WARNINGS /Isrc\pfta tests\pfta\test_reference_sha256d.c src\pfta\reference_sha256d.c /Fe:test_ref.exe
cl.exe /O2 /arch:AVX2 /nologo /D_CRT_SECURE_NO_WARNINGS /Isrc\pfta tests\pfta\test_hcc_interface.c src\pfta\hcc_interface.c src\pfta\reference_sha256d.c kernel_energy_opt.obj /Fe:test_hcc.exe
cl.exe /O2 /nologo /D_CRT_SECURE_NO_WARNINGS /Isrc\pfta tests\pfta\test_nonce_scheduler.c src\pfta\nonce_scheduler.c /Fe:test_sched.exe
cl.exe /O2 /nologo /D_CRT_SECURE_NO_WARNINGS /Isrc\pfta tests\pfta\test_power_controller.c src\pfta\power_controller.c /Fe:test_power.exe
cl.exe /O2 /nologo /D_CRT_SECURE_NO_WARNINGS /Isrc\pfta tests\pfta\test_telemetry.c src\pfta\telemetry.c pdh.lib /Fe:test_telem.exe
cl.exe /O2 /arch:AVX2 /nologo /D_CRT_SECURE_NO_WARNINGS /Isrc\pfta tests\pfta\test_pfta_full.c ^
    src\pfta\pfta_controller.c src\pfta\power_controller.c src\pfta\nonce_scheduler.c ^
    src\pfta\telemetry.c src\pfta\cpu_topology.c src\pfta\hcc_interface.c src\pfta\reference_sha256d.c ^
    kernel_energy_opt.obj pdh.lib powrprof.lib advapi32.lib /Fe:test_pfta.exe

echo ================================================================================
echo PFTA BUILD SUCCESSFUL: pfta.exe ready for physical benchmarking
echo ================================================================================
