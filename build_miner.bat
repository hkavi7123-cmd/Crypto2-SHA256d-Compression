@echo off
call "C:\Program Files (x86)\Microsoft Visual Studio\18\BuildTools\VC\Auxiliary\Build\vcvars64.bat" >nul 2>&1
ml64 /c /nologo kernel_sha_4way_B.asm
cl /O2 /arch:AVX2 /c /nologo kernel_sha_4way_A.c
cl.exe /O2 /W3 /nologo miner.c kernel_energy_opt.obj kernel_candidate_D.obj kernel_shani_2way.obj kernel_sha_4way_A.obj kernel_sha_4way_B.obj /Fe:miner.exe
