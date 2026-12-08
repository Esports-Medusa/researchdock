#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
test "$#" -eq 0 || { printf 'Usage: sh scripts/demo_m3.sh\n' >&2; exit 2; }
exec .local/api-venv/bin/python scripts/demo_m3.py
