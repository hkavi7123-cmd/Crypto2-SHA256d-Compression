param(
    [string]$Mode = "release"
)

$vcvars = "C:\Program Files (x86)\Microsoft Visual Studio\18\BuildTools\VC\Auxiliary\Build\vcvars64.bat"
if ($Mode -eq "asan") {
    cmd.exe /c "call `"$vcvars`" >nul 2>&1 && cl.exe /nologo /std:c11 /fsanitize=address /Zi /W4 /arch:AVX2 sha256_scanner.c /Fe:scanner_asan.exe /link /DEBUG"
} else {
    cmd.exe /c "call `"$vcvars`" >nul 2>&1 && cl.exe /nologo /std:c11 /O2 /arch:AVX2 /DNDEBUG /W4 sha256_scanner.c /Fe:scanner.exe"
}
if ($LASTEXITCODE -ne 0) {
    Write-Error "Build failed with exit code $LASTEXITCODE"
    exit $LASTEXITCODE
}
