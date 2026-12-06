param([string]$Python)

$ErrorActionPreference = 'Stop'
$project = Split-Path -Parent $PSScriptRoot
if (-not $Python) {
    $Python = Join-Path $project '.venv\Scripts\python.exe'
}
$Python = (Resolve-Path -LiteralPath $Python).Path
$target = Join-Path $project 'build\windows'
$runtimeCheck = Join-Path $PSScriptRoot 'verify_windows_runtime.py'
$buildOriginalPath = $env:Path
$buildOriginalCache = $env:PYINSTALLER_CONFIG_DIR

Push-Location -LiteralPath $project
try {
    $pythonHome = & $Python -c 'import sys; print(sys.base_prefix)'
    if ($LASTEXITCODE -ne 0) { throw 'Could not locate the selected Python installation.' }
    $env:Path = @((Split-Path -Parent $Python), $pythonHome, (Join-Path $env:SystemRoot 'System32'), $env:SystemRoot) -join ';'
    $env:PYINSTALLER_CONFIG_DIR = Join-Path $target 'cache'
    $architecture = & $Python -c 'import platform; print(platform.machine())'
    if ($LASTEXITCODE -ne 0 -or $architecture -ne 'AMD64') { throw 'Use 64-bit Windows Python.' }
    & $Python -B $runtimeCheck
    if ($LASTEXITCODE -ne 0) { throw 'The Windows build runtime does not match the release pins.' }
    & $Python -m PyInstaller --noconfirm --clean --workpath (Join-Path $target 'work') --distpath $target packaging/windows.spec
    if ($LASTEXITCODE -ne 0) { throw 'Windows executable build failed.' }

    $exe = Join-Path $target 'Password-Security-Checker.exe'
    & $Python -B $runtimeCheck $exe
    if ($LASTEXITCODE -ne 0) { throw 'The bundled Windows runtime does not match the build runtime.' }
    $signature = Get-AuthenticodeSignature -LiteralPath $exe
    if ($signature.Status -ne 'NotSigned') { throw "Expected an unsigned executable. Found $($signature.Status)." }
    $hash = (Get-FileHash -LiteralPath $exe -Algorithm SHA256).Hash.ToLowerInvariant()
    Set-Content -LiteralPath "$exe.sha256" -Value "$hash  Password-Security-Checker.exe" -Encoding Ascii
    Get-Item -LiteralPath $exe | Select-Object FullName, Length
    Write-Output "$hash  NotSigned"
} finally {
    $env:Path = $buildOriginalPath
    $env:PYINSTALLER_CONFIG_DIR = $buildOriginalCache
    Pop-Location
}
