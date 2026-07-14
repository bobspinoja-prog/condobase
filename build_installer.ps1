$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
$InstallerDir = Join-Path $Root "installer"
$DistAppDir = Join-Path $Root "dist\CondoBase"
$DistApiDir = Join-Path $Root "dist\CondoBaseApi"
$OutputDir = Join-Path $InstallerDir "output"
$SpecPath = Join-Path $Root "CondoBase.spec"
$ApiSpecPath = Join-Path $Root "CondoBaseApi.spec"
$IssPath = Join-Path $InstallerDir "CondoBase.iss"

function Resolve-InnoCompiler {
    $command = Get-Command "ISCC.exe" -ErrorAction SilentlyContinue
    if ($command) {
        return $command.Source
    }

    $candidates = @(
        (Join-Path $env:LOCALAPPDATA "Programs\Inno Setup 6\ISCC.exe"),
        "C:\Program Files (x86)\Inno Setup 6\ISCC.exe",
        "C:\Program Files\Inno Setup 6\ISCC.exe"
    )

    foreach ($candidate in $candidates) {
        if (Test-Path -LiteralPath $candidate) {
            return $candidate
        }
    }

    throw "ISCC.exe nao encontrado. Instale o Inno Setup 6."
}

function Remove-BuildDirectory {
    param([string] $Path)

    if (-not (Test-Path -LiteralPath $Path)) {
        return
    }

    $resolvedRoot = (Resolve-Path -LiteralPath $Root).Path
    $resolvedPath = (Resolve-Path -LiteralPath $Path).Path
    if (-not $resolvedPath.StartsWith($resolvedRoot, [System.StringComparison]::OrdinalIgnoreCase)) {
        throw "Caminho fora do projeto: $resolvedPath"
    }

    Remove-Item -LiteralPath $resolvedPath -Recurse -Force
}

Set-Location $Root

Write-Host "Instalando dependencias de runtime..."
python -m pip install -r requirements.txt
python -m pip install -r backend\requirements.txt

Write-Host "Instalando dependencias de build..."
python -m pip install -r requirements-build.txt

Write-Host "Limpando artefatos anteriores..."
Remove-BuildDirectory (Join-Path $Root "build")
Remove-BuildDirectory $DistAppDir
Remove-BuildDirectory $DistApiDir
Remove-BuildDirectory $OutputDir

Write-Host "Gerando executavel desktop com PyInstaller..."
python -m PyInstaller --clean --noconfirm $SpecPath

if (-not (Test-Path -LiteralPath (Join-Path $DistAppDir "CondoBase.exe"))) {
    throw "PyInstaller nao gerou dist\CondoBase\CondoBase.exe."
}

Write-Host "Gerando host local da API com PyInstaller..."
python -m PyInstaller --clean --noconfirm $ApiSpecPath

if (-not (Test-Path -LiteralPath (Join-Path $DistApiDir "CondoBaseApi.exe"))) {
    throw "PyInstaller nao gerou dist\CondoBaseApi\CondoBaseApi.exe."
}

$Iscc = Resolve-InnoCompiler
Write-Host "Compilando instalador com Inno Setup..."
& $Iscc $IssPath

$Installer = Get-ChildItem -LiteralPath $OutputDir -Filter "CondoBase_Setup_*.exe" |
    Sort-Object LastWriteTime -Descending |
    Select-Object -First 1

if (-not $Installer) {
    throw "Instalador nao encontrado em $OutputDir."
}

Write-Host ""
Write-Host "Instalador criado:"
Write-Host $Installer.FullName
