@echo off
setlocal
call "C:\Program Files (x86)\Microsoft Visual Studio\18\BuildTools\VC\Auxiliary\Build\vcvars64.bat" >nul 2>&1
cl.exe /O2 /W3 /nologo /Isrc\pfta src\pfta\reference_sha256d_cli.c src\pfta\reference_sha256d.c /Fe:reference_sha256d.exe
if %ERRORLEVEL% EQU 0 (
    echo BUILD STATUS: PASS - reference_sha256d.exe built successfully
) else (
    echo BUILD STATUS: FAIL - Error %ERRORLEVEL%
)
