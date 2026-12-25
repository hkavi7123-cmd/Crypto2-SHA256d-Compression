@echo off
call "C:\Program Files (x86)\Microsoft Visual Studio\18\BuildTools\VC\Auxiliary\Build\vcvars64.bat" >nul 2>&1
cl.exe /O2 /W3 /nologo miner.c kernel_energy_opt.obj kernel_candidate_D.obj kernel_shani_2way.obj /Fe:miner.exe
