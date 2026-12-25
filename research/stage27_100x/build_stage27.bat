@echo off
setlocal
echo ================================================================================
echo COMPILING STAGE 27 UNIFIED BENCHMARK & VALIDATION ENGINE (MSVC x64)
echo ================================================================================

call "C:\Program Files (x86)\Microsoft Visual Studio\18\BuildTools\VC\Auxiliary\Build\vcvars64.bat" >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Visual Studio vcvars64.bat failed to initialize.
    exit /b 1
)

echo [1/6] Assembling Variant A (kernel_variant_a.asm)...
ml64 /c /nologo /Foresearch\stage27_100x\kernel_variant_a.obj research\stage27_100x\kernel_variant_a.asm
if errorlevel 1 exit /b 1

echo [2/6] Assembling Variant B (kernel_variant_b.asm)...
ml64 /c /nologo /Foresearch\stage27_100x\kernel_variant_b.obj research\stage27_100x\kernel_variant_b.asm
if errorlevel 1 exit /b 1

echo [3/6] Assembling Variant E (kernel_variant_e.asm)...
ml64 /c /nologo /Foresearch\stage27_100x\kernel_variant_e.obj research\stage27_100x\kernel_variant_e.asm
if errorlevel 1 exit /b 1

echo [4/6] Assembling 1-Way and 4-Way Kernels...
ml64 /c /nologo /Foresearch\stage27_100x\kernel_1way.obj research\stage27_100x\kernel_1way.asm
if errorlevel 1 exit /b 1
ml64 /c /nologo /Foresearch\stage27_100x\kernel_4way.obj research\stage27_100x\kernel_4way.asm
if errorlevel 1 exit /b 1

echo [5/6] Compiling Variant C and 3-Way C Kernels...
cl.exe /O2 /arch:AVX2 /c /nologo /Foresearch\stage27_100x\kernel_variant_c.obj research\stage27_100x\kernel_variant_c.c
if errorlevel 1 exit /b 1
cl.exe /O2 /arch:AVX2 /c /nologo /Foresearch\stage27_100x\kernel_3way.obj research\stage27_100x\kernel_3way.c
if errorlevel 1 exit /b 1

echo [6/6] Compiling and Linking stage27_harness.exe...
cl.exe /O2 /arch:AVX2 /W3 /nologo /D_CRT_SECURE_NO_WARNINGS ^
    research\stage27_100x\stage27_harness.c ^
    research\stage27_100x\kernel_variant_a.obj ^
    research\stage27_100x\kernel_variant_b.obj ^
    research\stage27_100x\kernel_variant_c.obj ^
    research\stage27_100x\kernel_variant_e.obj ^
    research\stage27_100x\kernel_1way.obj ^
    research\stage27_100x\kernel_3way.obj ^
    research\stage27_100x\kernel_4way.obj ^
    pdh.lib psapi.lib advapi32.lib ^
    /Fe:research\stage27_100x\stage27_harness.exe

if errorlevel 1 (
    echo [ERROR] Compilation of stage27_harness.exe failed.
    exit /b 1
)

echo ================================================================================
echo BUILD SUCCESSFUL: research\stage27_100x\stage27_harness.exe ready
echo ================================================================================
