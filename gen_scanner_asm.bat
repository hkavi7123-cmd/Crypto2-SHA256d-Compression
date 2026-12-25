@echo off
call "C:\Program Files (x86)\Microsoft Visual Studio\18\BuildTools\VC\Auxiliary\Build\vcvars64.bat" >nul 2>&1
cl.exe /nologo /std:c11 /O2 /arch:AVX2 /DNDEBUG /W4 /Fasha256_scanner.asm -c sha256_scanner.c
