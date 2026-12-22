#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
python3 -c 'import sys; sys.exit(0 if __debug__ else "Verification requires Python assertions")'
test "$#" -eq 0 || { printf 'Usage: sh scripts/verify_reconcile.sh\n' >&2; exit 2; }
if [ ! -e .local/api-venv ]; then
    python3 -c 'import sys; assert sys.version_info[:2] == (3, 13)'
    python3 -m venv .local/api-venv
fi
.local/api-venv/bin/python -c 'import sys; assert sys.prefix != sys.base_prefix and sys.version_info[:2] == (3, 13)'
exec .local/api-venv/bin/python scripts/verify_reconcile.py
