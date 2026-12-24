#!/usr/bin/env bash
set -euo pipefail

usage() {
  echo "Uso: $0 <nombre-del-codespace> [puerto-local]" >&2
  echo "Ejemplo: $0 mi-codespace 1521" >&2
}

if [[ $# -lt 1 || $# -gt 2 ]]; then
  usage
  exit 2
fi

codespace=$1
local_port=${2:-1521}

if [[ ! $local_port =~ ^[0-9]+$ ]] || (( local_port < 1 || local_port > 65535 )); then
  echo "Error: el puerto local debe ser un número entre 1 y 65535." >&2
  exit 2
fi

if ! command -v gh >/dev/null 2>&1; then
  echo "Error: instala GitHub CLI (gh) antes de ejecutar este script." >&2
  exit 1
fi

if ! gh auth status >/dev/null 2>&1; then
  echo "Error: inicia sesión en GitHub CLI con 'gh auth login'." >&2
  exit 1
fi

echo "Conectando el puerto 1521 de $codespace a localhost:$local_port. Ctrl+C para cerrar el túnel."
exec gh codespace ports forward "1521:$local_port" --codespace "$codespace"
