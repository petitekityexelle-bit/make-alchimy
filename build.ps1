# Build script para Windows PowerShell
# Uso: Abra PowerShell, ative virtualenv e rode: .\build.ps1

$exeName = "Arkadia-Alq-Tool.exe"
$entry = "main.py"
$venvPython = Join-Path $PSScriptRoot "..\.venv\Scripts\python.exe"
$distDir = Join-Path $PSScriptRoot "dist"
$buildDir = Join-Path $PSScriptRoot "build"

if (-not (Test-Path $venvPython)) {
    Write-Host "Python do venv nao encontrado: $venvPython" -ForegroundColor Red
    exit 1
}

Write-Host "Usando Python:"
& $venvPython --version
if ($LASTEXITCODE -ne 0) {
    exit $LASTEXITCODE
}

Write-Host "Criando build unico com PyInstaller..."

foreach ($path in @($distDir, $buildDir)) {
    if (Test-Path $path) {
        try {
            Remove-Item -LiteralPath $path -Recurse -Force -ErrorAction Stop
        } catch {
            Write-Host "Falha ao limpar: $path" -ForegroundColor Red
            Write-Host $_.Exception.Message -ForegroundColor Red
            Write-Host "Feche qualquer instancia aberta de $exeName e tente novamente." -ForegroundColor Yellow
            exit 1
        }
    }
}

# montar argumentos do pyinstaller de forma segura
$pyArgs = @('--noconfirm','--onefile','--windowed','--name',$exeName)

$excludeModules = @(
    'PySide6.QtQml',
    'PySide6.QtQuick',
    'PySide6.QtPdf',
    'PySide6.QtVirtualKeyboard',
    'PySide6.QtOpenGL',
    'PySide6.QtNetwork',
    'PIL.AvifImagePlugin',
    'PIL.WebPImagePlugin',
    'PIL.ImageTk',
    'PIL.ImageCms'
)
foreach ($module in $excludeModules) {
    $pyArgs += '--exclude-module'
    $pyArgs += $module
}

# incluir assets se existirem
if (Test-Path "style.qss") {
    Write-Host "Incluindo style.qss no bundle"
    $pyArgs += '--add-data'; $pyArgs += 'style.qss;.'
}
if (Test-Path "Icon1.ico") {
    Write-Host "Incluindo Icon1.ico e embutindo como icone do exe"
    $pyArgs += '--add-data'; $pyArgs += 'Icon1.ico;.'
    $pyArgs += '--icon'; $pyArgs += 'Icon1.ico'
}
if (Test-Path "data") {
    Write-Host "Incluindo data no bundle"
    $pyArgs += '--add-data'; $pyArgs += 'data;data'
}
if (Test-Path "UI") {
    Write-Host "Incluindo UI no bundle"
    $pyArgs += '--add-data'; $pyArgs += 'UI;UI'
}
# entrypoint
$pyArgs += $entry

Write-Host ("Executando PyInstaller: python -m PyInstaller " + ($pyArgs -join ' '))
& $venvPython -m PyInstaller @pyArgs
if ($LASTEXITCODE -ne 0) {
    Write-Host "Falha ao criar EXE. Verifique logs do PyInstaller." -ForegroundColor Red
    exit $LASTEXITCODE
}

if (Test-Path "dist\$exeName") {
    Write-Host "Build criado: dist\$exeName"
} else {
    Write-Host "Falha ao criar EXE. Verifique logs do PyInstaller." -ForegroundColor Red
}
