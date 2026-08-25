#!/usr/bin/env python3
"""Registra este servidor MCP en la configuracion de Claude Desktop.

Lo usan tanto install.sh (macOS/Linux) como install.ps1 (Windows), para que la
fusion del JSON —la parte que puede romper la configuracion del usuario— tenga
una sola implementacion probada.

Uso: python configure.py [/ruta/al/python] [/ruta/al/server.py]
"""

from __future__ import annotations

import json
import os
import shutil
import sys
import time
from pathlib import Path

SERVER_KEY = "youtube-transcript"


def config_path() -> Path:
    """Ruta del claude_desktop_config.json segun el sistema operativo."""
    if sys.platform == "win32":
        base = Path(os.environ.get("APPDATA", Path.home() / "AppData" / "Roaming"))
        return base / "Claude" / "claude_desktop_config.json"
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / "Claude" / "claude_desktop_config.json"
    return Path.home() / ".config" / "Claude" / "claude_desktop_config.json"


def main() -> int:
    python_bin = sys.argv[1] if len(sys.argv) > 1 else sys.executable
    server_path = sys.argv[2] if len(sys.argv) > 2 else str(Path(__file__).resolve().parent / "server.py")

    server_path = str(Path(server_path).resolve())
    if not Path(server_path).is_file():
        print(f"    [X] No encuentro server.py en {server_path}")
        return 1

    destino = config_path()
    destino.parent.mkdir(parents=True, exist_ok=True)

    if destino.is_file():
        respaldo = destino.with_suffix(f".json.backup.{time.strftime('%Y%m%d%H%M%S')}")
        shutil.copy2(destino, respaldo)
        print(f"    [i] Respaldo de tu configuracion actual: {respaldo}")
        try:
            texto = destino.read_text(encoding="utf-8").strip()
            config = json.loads(texto) if texto else {}
            if not isinstance(config, dict):
                raise ValueError("el JSON de nivel superior no es un objeto")
        except (json.JSONDecodeError, ValueError, UnicodeDecodeError) as exc:
            print(f"    [X] Tu claude_desktop_config.json no es JSON valido: {exc}")
            print("        No se modifico nada. Corrigelo y vuelve a ejecutar el instalador.")
            return 1
    else:
        print("    [i] No existia configuracion previa; se crea una nueva.")
        config = {}

    servidores = config.get("mcpServers")
    if not isinstance(servidores, dict):
        servidores = {}

    previos = [nombre for nombre in servidores if nombre != SERVER_KEY]
    servidores[SERVER_KEY] = {"command": python_bin, "args": [server_path]}
    config["mcpServers"] = servidores

    destino.write_text(
        json.dumps(config, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    print(f"    [OK] Bloque '{SERVER_KEY}' agregado en {destino}")
    if previos:
        print(f"    [OK] Se conservaron tus otros servidores: {', '.join(previos)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
