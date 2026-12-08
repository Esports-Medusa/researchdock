#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
test "$#" -eq 0 || { printf 'Usage: sh scripts/verify_worker_loss.sh\n' >&2; exit 2; }
.local/api-venv/bin/python -c 'import sys; assert sys.prefix != sys.base_prefix and sys.version_info[:2] == (3, 13)'
exec .local/api-venv/bin/python scripts/verify_worker_loss.py
