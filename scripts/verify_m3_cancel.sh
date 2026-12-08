#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
test "$#" -eq 0 || { printf 'Usage: sh scripts/verify_m3_cancel.sh\n' >&2; exit 2; }
exec .local/api-venv/bin/python scripts/verify_m3_cancel.py
