@echo off
setlocal
call "C:\Program Files (x86)\Microsoft Visual Studio\18\BuildTools\VC\Auxiliary\Build\vcvars64.bat" >nul 2>&1
echo [1/2] Compiling and Linking residual_compressed_sha256d.exe...
cl.exe /O2 /W3 /nologo /I. /Isrc\pfta residual_compressed_sha256d.c src\pfta\reference_sha256d.c kernel_energy_opt.obj kernel_shani_2way.obj kernel_sha_4way_A.obj kernel_sha_4way_B.obj /Fe:residual_compressed_sha256d.exe
if %ERRORLEVEL% EQU 0 (
    echo ================================================================================
    echo BUILD STATUS: PASS - residual_compressed_sha256d.exe built successfully
    echo ================================================================================
) else (
    echo ================================================================================
    echo BUILD STATUS: FAIL - Error %ERRORLEVEL%
    echo ================================================================================
)
