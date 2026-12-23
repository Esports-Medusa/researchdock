#!/bin/sh
# Project-local dependency setup, fast checks, and isolated integration entry points.
set -eu
cd "$(dirname "$0")/.."
test "$#" -eq 1 || { echo 'Usage: sh scripts/local_delivery.sh setup|quick|demo|lifecycle|identity-start|identity-cleanup|permissions|queue|mixed|service|update' >&2; exit 2; }
export PYTHONDONTWRITEBYTECODE=1 PIP_DISABLE_PIP_VERSION_CHECK=1
export PIP_CACHE_DIR="$PWD/.local/pip-cache"
export npm_config_cache="$PWD/.local/npm-cache"
python=.local/api-venv/bin/python
if [ "$1" = setup ]; then
    python3.13 -c 'import sys; sys.exit(0 if __debug__ and sys.version_info[:2] == (3, 13) else "Unoptimized Python 3.13 required")'
    if [ ! -e .local/api-venv ]; then
        python3.13 -m venv .local/api-venv
    fi
fi
"$python" -c 'import sys; sys.exit(0 if __debug__ and sys.prefix != sys.base_prefix and sys.version_info[:2] == (3, 13) else "Unoptimized project Python 3.13 venv required")'
case "$1" in
    setup)
        "$python" -m pip install --cache-dir .local/pip-cache -r api/requirements.txt -c api/local-constraints.txt
        "$python" -m pip check
        if [ ! -d web/node_modules ]; then
            npm --prefix web ci --no-audit --no-fund
        fi
        npm --prefix web ls --depth=0
        ;;
    quick)
        "$python" -m pip check
        "$python" -m unittest discover -s tests -p 'test_*.py'
        node --test web/tests/session.test.js
        ;;
    demo) exec "$python" scripts/demo_m3s.py ;;
    lifecycle) exec "$python" scripts/verify_local_lifecycle.py ;;
    identity-start|identity-cleanup) exec "$python" scripts/verify_service_identity.py "${1#identity-}" ;;
    permissions) exec "$python" scripts/verify_service_permissions.py ;;
    mixed) exec "$python" scripts/verify_service_load.py --round 1 ;;
    service) exec "$python" scripts/verify_service.py ;;
    update) exec "$python" scripts/verify_service_update.py ;;
    queue) exec "$python" scripts/verify_service_queue.py ;;
    *) echo 'Unknown verification mode' >&2; exit 2 ;;
esac
