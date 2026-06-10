#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

PY="${PYTHON:-python3.13}"
if ! command -v "$PY" >/dev/null 2>&1; then
  PY=python3
fi

if [[ ! -d .venv ]]; then
  "$PY" -m venv .venv
fi
# shellcheck disable=SC1091
source .venv/bin/activate
pip install -q -r requirements.txt
export PYTHONPATH="$(pwd)${PYTHONPATH:+:$PYTHONPATH}"

HOST="${STRATUM_HOST:-127.0.0.1}"

pick_port() {
  local host="$1" start="$2" end="$3" require_exact="${4:-0}"
  "$PY" - "$host" "$start" "$end" "$require_exact" <<'PY'
import socket
import sys

host, start, end, require_exact = sys.argv[1:5]
start, end = int(start), int(end)
require_exact = require_exact == "1"

def port_free(port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        try:
            s.bind((host, port))
            return True
        except OSError:
            return False

if require_exact:
    if port_free(start):
        print(start)
        sys.exit(0)
    print(
        f"Port {start} is already in use on {host}. "
        f"Unset STRATUM_PORT to auto-pick a free port, or choose another.",
        file=sys.stderr,
    )
    sys.exit(1)

for port in range(start, end + 1):
    if port_free(port):
        print(port)
        sys.exit(0)

print(f"No free port found on {host} in range {start}-{end}.", file=sys.stderr)
sys.exit(1)
PY
}

if [[ -n "${STRATUM_PORT:-}" ]]; then
  PORT="$(pick_port "$HOST" "$STRATUM_PORT" "$STRATUM_PORT" 1)"
else
  PORT="$(pick_port "$HOST" 8090 8110 0)"
fi

echo "Stratum → http://${HOST}:${PORT}/"
echo "         portal: http://${HOST}:${PORT}/portal"
exec uvicorn api.app:app --host "$HOST" --port "$PORT" --reload
