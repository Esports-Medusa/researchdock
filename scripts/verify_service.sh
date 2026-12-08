#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
test "$#" -eq 0 || { printf 'Usage: sh scripts/verify_service.sh\n' >&2; exit 2; }
.local/api-venv/bin/python scripts/verify_service.py
exec .local/api-venv/bin/python scripts/verify_service_queue.py
