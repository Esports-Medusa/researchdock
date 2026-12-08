#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
test "$#" -eq 1 || { printf 'Usage: sh scripts/verify_service_regressions.sh permissions|loss|cancel\n' >&2; exit 2; }
exec .local/api-venv/bin/python scripts/verify_service_regressions.py "$1"
