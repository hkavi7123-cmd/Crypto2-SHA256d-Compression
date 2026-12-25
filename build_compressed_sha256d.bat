@echo off
setlocal
call "C:\Program Files (x86)\Microsoft Visual Studio\18\BuildTools\VC\Auxiliary\Build\vcvars64.bat" >nul 2>&1
echo [1/3] Assembling SIMD Production Kernels...
ml64 /c /nologo kernel_sha_4way_B.asm
echo [2/3] Compiling AVX2 Fallback Kernel...
cl /O2 /arch:AVX2 /c /nologo kernel_sha_4way_A.c
echo [3/3] Compiling and Linking compressed_sha256d.exe...
cl.exe /O2 /W3 /nologo /I. /Isrc\pfta compressed_sha256d.c src\pfta\reference_sha256d.c kernel_energy_opt.obj kernel_shani_2way.obj kernel_sha_4way_A.obj kernel_sha_4way_B.obj /Fe:compressed_sha256d.exe
if %ERRORLEVEL% EQU 0 (
    echo ================================================================================
    echo BUILD STATUS: PASS - compressed_sha256d.exe built successfully
    echo ================================================================================
) else (
    echo ================================================================================
    echo BUILD STATUS: FAIL - Error %ERRORLEVEL%
    echo ================================================================================
)
