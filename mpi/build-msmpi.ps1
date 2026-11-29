# Build the six assignment programs with the x64 MSVC compiler and MS-MPI.
$ErrorActionPreference = 'Stop'

$sdkRoot = Join-Path ${env:ProgramFiles(x86)} 'Microsoft SDKs\MPI'
$include = if ($env:MSMPI_INC) { $env:MSMPI_INC } else { Join-Path $sdkRoot 'Include' }
$lib64 = if ($env:MSMPI_LIB64) { $env:MSMPI_LIB64 } else { Join-Path $sdkRoot 'Lib\x64' }
$mpiLibrary = Join-Path $lib64 'msmpi.lib'
if (!(Test-Path -LiteralPath (Join-Path $include 'mpi.h')) -or
    !(Test-Path -LiteralPath $mpiLibrary)) {
    throw 'MS-MPI SDK is missing. Run msmpisdk.msi from Downloads. The separate msmpisetup.exe installs the runtime only.'
}

if (!(Get-Command cl.exe -ErrorAction SilentlyContinue) -or $env:VSCMD_ARG_TGT_ARCH -ne 'x64') {
    $vswhere = Join-Path ${env:ProgramFiles(x86)} 'Microsoft Visual Studio\Installer\vswhere.exe'
    if (!(Test-Path -LiteralPath $vswhere)) {
        throw 'Install Visual Studio Build Tools with Desktop development with C++ selected.'
    }
    $installations = & $vswhere -all -products '*' -property installationPath
    $vcvars = $installations | ForEach-Object {
        Join-Path $_ 'VC\Auxiliary\Build\vcvars64.bat'
    } | Where-Object { Test-Path -LiteralPath $_ } | Select-Object -First 1
    if (!$vcvars) {
        throw 'The x64 C++ tools are missing. Open Visual Studio Installer and install Desktop development with C++.'
    }

    $compilerEnvironment = & $env:ComSpec /d /c ('call "' + $vcvars + '" >nul && set')
    if ($LASTEXITCODE -ne 0) {
        throw 'Could not initialize the x64 compiler. Check Visual Studio Installer for an unfinished installation.'
    }
    foreach ($entry in $compilerEnvironment) {
        if ($entry -match '^(PATH|INCLUDE|LIB|LIBPATH)=(.*)$') {
            [Environment]::SetEnvironmentVariable($Matches[1], $Matches[2], 'Process')
        }
    }
    if (!(Get-Command cl.exe -ErrorAction SilentlyContinue)) {
        throw 'cl.exe is missing. Finish installing Desktop development with C++ in Visual Studio Installer.'
    }
}

$programs = 'q1a_chain', 'q1b_ring', 'q1c_exchange', 'q2a_sum', 'q2b_primes', 'q2c_matvec'
$bin = Join-Path $PSScriptRoot 'bin'
New-Item -ItemType Directory -Force -Path $bin | Out-Null
foreach ($program in $programs) {
    $source = Join-Path $PSScriptRoot "$program.c"
    $output = Join-Path $bin "$program.exe"
    $object = Join-Path $bin "$program.obj"
    & cl.exe /nologo /std:c11 /O2 /W4 "/I$include" "/Fo$object" "/Fe$output" $source $mpiLibrary
    if ($LASTEXITCODE -ne 0) { throw "Failed to build $program" }
}

