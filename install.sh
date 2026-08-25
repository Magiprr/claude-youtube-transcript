#!/usr/bin/env bash
#
# Instalador de claude-youtube-transcript para Claude Desktop (macOS / Linux).
# Instala dependencias y registra el servidor MCP sin pisar tu configuracion.
#
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SERVER_PATH="$SCRIPT_DIR/server.py"

echo ""
echo "🎬  Instalador de claude-youtube-transcript"
echo "─────────────────────────────────────────────"

# ── 1. Comprobaciones previas ────────────────────────────────────────────────
if ! command -v python3 >/dev/null 2>&1; then
  echo "❌  No encuentro python3 en el PATH."
  echo "    Instalalo con: brew install python3"
  exit 1
fi

PYTHON_BIN="$(command -v python3)"
echo "🐍  Python:   $PYTHON_BIN  ($("$PYTHON_BIN" --version 2>&1))"
echo "📄  Servidor: $SERVER_PATH"

if [[ ! -f "$SERVER_PATH" ]]; then
  echo "❌  No encuentro server.py junto a este script."
  exit 1
fi

# ── 2. Dependencias ──────────────────────────────────────────────────────────
echo ""
echo "📦  [1/3] Instalando dependencias..."
if ! "$PYTHON_BIN" -m pip install -r "$SCRIPT_DIR/requirements.txt" --break-system-packages --quiet 2>/dev/null; then
  echo "    ↩︎  Reintento sin --break-system-packages (pip antiguo)..."
  "$PYTHON_BIN" -m pip install -r "$SCRIPT_DIR/requirements.txt" --quiet
fi
echo "    ✅  Dependencias listas."

# ── 3. Configuracion de Claude Desktop ───────────────────────────────────────
echo ""
echo "🔧  [2/3] Registrando el servidor en Claude Desktop..."
"$PYTHON_BIN" "$SCRIPT_DIR/configure.py" "$PYTHON_BIN" "$SERVER_PATH"

# ── 4. Verificacion ──────────────────────────────────────────────────────────
echo ""
echo "🧪  [3/3] Verificando que el servidor importe..."
if "$PYTHON_BIN" -c "import sys; sys.path.insert(0, '$SCRIPT_DIR'); import server" 2>/dev/null; then
  echo "    ✅  server.py carga correctamente."
else
  echo "    ⚠️   server.py no pudo importarse. Revisa las dependencias con:"
  echo "        $PYTHON_BIN -m pip install -r $SCRIPT_DIR/requirements.txt --break-system-packages"
fi

cat <<'FIN'

─────────────────────────────────────────────
🎉  Listo.

   Para terminar:
   1. 🔄  Cierra Claude Desktop por completo (Cmd + Q, no solo la ventana).
   2. 🚀  Vuelve a abrirlo.
   3. 🔨  Deberias ver la herramienta "get_transcript" en el menu de
          herramientas (icono de conectores/MCP).

   Pruebalo pegando en el chat:
   "Resumeme este video: https://www.youtube.com/watch?v=dQw4w9WgXcQ"
─────────────────────────────────────────────
FIN
