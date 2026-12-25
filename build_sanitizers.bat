@echo off
setlocal
call "C:\Program Files (x86)\Microsoft Visual Studio\18\BuildTools\VC\Auxiliary\Build\vcvars64.bat" >nul 2>&1
set "CLANG=C:\Users\deshm\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin\clang.exe"
echo =================================================================
echo Building with Clang AddressSanitizer + UndefinedBehaviorSanitizer
echo Flags: -fsanitize=address,undefined -Wall -Wextra -Werror -fno-strict-aliasing
echo =================================================================
"%CLANG%" --target=x86_64-pc-windows-msvc -std=c11 -O1 -g -mavx2 -msha -Wall -Wextra -Werror -fno-strict-aliasing -fsanitize=address,undefined -c sha256_scanner.c -o scanner_san.obj
if %ERRORLEVEL% NEQ 0 (
    echo Clang compilation failed with exit code %ERRORLEVEL%
    exit /b %ERRORLEVEL%
)

link.exe /nologo /debug scanner_san.obj clang_rt.asan_dynamic-x86_64.lib clang_rt.asan_dynamic_runtime_thunk-x86_64.lib clang_rt.ubsan_standalone-x86_64.lib libucrt.lib libcmt.lib libvcruntime.lib kernel32.lib /out:scanner_san.exe
if %ERRORLEVEL% NEQ 0 (
    echo Linking failed with exit code %ERRORLEVEL%
    exit /b %ERRORLEVEL%
)
echo Successfully built scanner_san.exe!
echo Running verification suite under ASan + UBSan...
scanner_san.exe --verify --quick
