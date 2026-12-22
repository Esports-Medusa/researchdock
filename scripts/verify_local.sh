#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
python3 -c 'import sys; sys.exit(0 if __debug__ else "Verification requires Python assertions")'
if [ "$#" -ne 0 ]; then
    printf '%s\n' 'Usage: sh scripts/verify_local.sh' >&2
    exit 2
fi
# The working Conda interpreter may create a venv; no packages enter Conda base.
python3 -c 'import sys; assert sys.version_info[:2] == (3, 13), "Python 3.13 required"'
mkdir -p .local
if [ ! -e .local/statistics-venv ]; then
    python3 -m venv --without-pip .local/statistics-venv
fi
.local/statistics-venv/bin/python -c 'import sys; assert sys.prefix != sys.base_prefix and sys.version_info[:2] == (3, 13), "Use a Python 3.13 project venv"'
exec .local/statistics-venv/bin/python scripts/verify_local.py
