#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
test "$#" -eq 0 || exit 2
exec .local/api-venv/bin/python scripts/verify_service_ui_jobs.py
