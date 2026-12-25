@echo off
setlocal
call "C:\Program Files (x86)\Microsoft Visual Studio\18\BuildTools\VC\Auxiliary\Build\vcvars64.bat" >nul 2>&1
set "CLANG=C:\Users\deshm\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin\clang.exe"
echo Compiling with Clang (%CLANG%)...
"%CLANG%" --target=x86_64-pc-windows-msvc -std=c11 -O2 -mavx2 -msha -Wall -Wextra -Werror -fno-strict-aliasing -c sha256_scanner.c -o scanner_clang.obj
if %ERRORLEVEL% NEQ 0 (
    echo Clang compilation failed with exit code %ERRORLEVEL%
    exit /b %ERRORLEVEL%
)
link.exe /nologo scanner_clang.obj libucrt.lib libcmt.lib libvcruntime.lib kernel32.lib /out:scanner_clang.exe
if %ERRORLEVEL% NEQ 0 (
    echo Clang build failed with exit code %ERRORLEVEL%
    exit /b %ERRORLEVEL%
)
echo Clang build succeeded: scanner_clang.exe
