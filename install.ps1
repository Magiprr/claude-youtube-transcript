#Requires -Version 5.1
<#
    Instalador de claude-youtube-transcript para Claude Desktop en Windows.

    Uso (PowerShell, en la carpeta del proyecto):
        powershell -ExecutionPolicy Bypass -File .\install.ps1
#>

$ErrorActionPreference = "Stop"

$ScriptDir  = Split-Path -Parent $MyInvocation.MyCommand.Path
$ServerPath = Join-Path $ScriptDir "server.py"
$ConfigPy   = Join-Path $ScriptDir "configure.py"

Write-Host ""
Write-Host "🎬  Instalador de claude-youtube-transcript" -ForegroundColor Cyan
Write-Host "─────────────────────────────────────────────"

# ── 1. Buscar Python ─────────────────────────────────────────────────────────
$PythonBin = $null
foreach ($candidato in @("python", "python3", "py")) {
    $cmd = Get-Command $candidato -ErrorAction SilentlyContinue
    if ($cmd) {
        # El alias de la Microsoft Store es un stub de 0 bytes que no ejecuta nada.
        if ($cmd.Source -and $cmd.Source -like "*WindowsApps*") { continue }
        $PythonBin = $cmd.Source
        break
    }
}

if (-not $PythonBin) {
    Write-Host "❌  No encuentro Python en el PATH." -ForegroundColor Red
    Write-Host "    Instalalo desde https://www.python.org/downloads/ y marca"
    Write-Host "    la casilla 'Add python.exe to PATH' durante la instalacion."
    exit 1
}

$Version = & $PythonBin --version 2>&1
Write-Host "🐍  Python:   $PythonBin  ($Version)"
Write-Host "📄  Servidor: $ServerPath"

if (-not (Test-Path $ServerPath)) {
    Write-Host "❌  No encuentro server.py junto a este script." -ForegroundColor Red
    exit 1
}

# ── 2. Dependencias ──────────────────────────────────────────────────────────
Write-Host ""
Write-Host "📦  [1/3] Instalando dependencias..."
$Requirements = Join-Path $ScriptDir "requirements.txt"
& $PythonBin -m pip install -r $Requirements --quiet
if ($LASTEXITCODE -ne 0) {
    Write-Host "❌  Fallo la instalacion de dependencias." -ForegroundColor Red
    exit 1
}
Write-Host "    ✅  Dependencias listas."

# ── 3. Configuracion de Claude Desktop ───────────────────────────────────────
# La fusion del JSON la hace configure.py, el mismo que usa el instalador de
# macOS: ConvertTo-Json trunca a profundidad 2 por defecto y romperia la
# configuracion anidada del usuario.
Write-Host ""
Write-Host "🔧  [2/3] Registrando el servidor en Claude Desktop..."
& $PythonBin $ConfigPy $PythonBin $ServerPath
if ($LASTEXITCODE -ne 0) {
    Write-Host "❌  No se pudo actualizar la configuracion." -ForegroundColor Red
    exit 1
}

# ── 4. Verificacion ──────────────────────────────────────────────────────────
Write-Host ""
Write-Host "🧪  [3/3] Verificando que el servidor importe..."
& $PythonBin -c "import sys; sys.path.insert(0, r'$ScriptDir'); import server" 2>$null
if ($LASTEXITCODE -eq 0) {
    Write-Host "    ✅  server.py carga correctamente."
} else {
    Write-Host "    ⚠️   server.py no pudo importarse. Revisa las dependencias con:" -ForegroundColor Yellow
    Write-Host "        $PythonBin -m pip install -r $Requirements"
}

Write-Host ""
Write-Host "─────────────────────────────────────────────"
Write-Host "🎉  Listo." -ForegroundColor Green
Write-Host ""
Write-Host "   Para terminar:"
Write-Host "   1. 🔄  Cierra Claude Desktop por completo. No basta con la X:"
Write-Host "          click derecho en el icono de la bandeja del sistema y 'Quit'."
Write-Host "   2. 🚀  Vuelve a abrirlo."
Write-Host "   3. 🔨  Deberias ver la herramienta ""get_transcript"" en el menu de"
Write-Host "          herramientas (icono de conectores/MCP)."
Write-Host ""
Write-Host "   Pruebalo pegando en el chat:"
Write-Host "   ""Resumeme este video: https://www.youtube.com/watch?v=dQw4w9WgXcQ"""
Write-Host "─────────────────────────────────────────────"
