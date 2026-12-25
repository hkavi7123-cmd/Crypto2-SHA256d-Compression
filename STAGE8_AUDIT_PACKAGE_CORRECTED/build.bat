@echo off
setlocal
call "C:\Program Files (x86)\Microsoft Visual Studio\18\BuildTools\VC\Auxiliary\Build\vcvars64.bat" >nul 2>&1
if "%1"=="asan" (
    echo Building ASan / debug scanner_asan.exe...
    cl.exe /nologo /std:c11 /fsanitize=address /Zi /W4 /arch:AVX2 sha256_scanner.c /Fe:scanner_asan.exe /link /DEBUG
) else (
    echo Building Release scanner.exe...
    cl.exe /nologo /std:c11 /O2 /arch:AVX2 /DNDEBUG /W4 sha256_scanner.c /Fe:scanner.exe
)
