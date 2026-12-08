#!/bin/sh
# Read-only probes. Do not source .env, install tools, start daemons or change contexts.
# Run from any directory with: sh scripts/diagnose_local.sh
if [ "${1-}" = "--help" ]; then
    printf '%s\n' 'Read-only Git/Python/Docker diagnostics; no database connection.' \
        'Output contains sanitized executable paths, versions, status and exit codes.' \
        'Exit 0: essential probes passed. Exit 1: prerequisites missing/blocked.'
    exit 0
fi
if [ "$#" -ne 0 ]; then
    printf '%s\n' 'Usage: sh scripts/diagnose_local.sh [--help]' >&2
    exit 2
fi

ready=1
classify() {
    case "$1" in
        *'Operation not permitted'*|*'operation not permitted'*|*'Permission denied'*|*'permission denied'*) printf 'permission-denied' ;;
        *'xcode-select:'*) printf 'developer-tools-launch-failed' ;;
        *'Cannot connect'*|*'Is the docker daemon running'*|*'connection refused'*) printf 'selected-endpoint-unreachable-daemon-or-target-unverified' ;;
        *'no such file or directory'*|*'No such file or directory'*) printf 'executable-or-endpoint-missing' ;;
        *) printf 'execution-failed-cause-unclassified' ;;
    esac
}
show_path() {
    case "$2" in
        "$HOME"/*) printf '%s.path=~/%s\n' "$1" "${2#"$HOME"/}" ;;
        /usr/*|/opt/*|/Applications/*|/Library/*|/bin/*) printf '%s.path=%s\n' "$1" "$2" ;;
        *) printf '%s.path=<custom-location-redacted>\n' "$1" ;;
    esac
}
find_tool() {
    tool_name=$1
    shift
    found=$(command -v "$tool_name" 2>/dev/null) || found=
    if [ -n "$found" ]; then
        return
    fi
    for candidate in "$@"; do
        if [ -x "$candidate" ]; then
            found=$candidate
            return
        fi
    done
}
probe() {
    label=$1
    shift
    # Capture stderr for classification only; never print context endpoints/configs.
    captured=$("$@" 2>&1)
    code=$?
    if [ "$code" -eq 0 ]; then
        case "$label" in
            git.version|python.version|docker.cli|docker.compose|docker.daemon|postgres.version)
                # Restrict output to the first version line; redact unexpected values.
                first_line=$(printf '%s\n' "$captured" | head -n 1)
                case "$first_line" in
                    *://*|*'/Users/'*|*'/home/'*) first_line='<unexpected-version-output-redacted>' ;;
                esac
                printf '%s.version=%s\n' "$label" "$first_line"
                ;;
        esac
        printf '%s.status=available exit_code=0\n' "$label"
    else
        printf '%s.status=%s exit_code=%s\n' "$label" "$(classify "$captured")" "$code"
        ready=0
    fi
}

find_tool git /opt/homebrew/bin/git /usr/local/bin/git /Library/Developer/CommandLineTools/usr/bin/git
if [ -n "$found" ]; then
    show_path git "$found"
    probe git.version "$found" --version
else
    printf 'git.status=not-found-in-PATH-or-checked-locations exit_code=NA\n'
    ready=0
fi
find_tool python3 /opt/homebrew/bin/python3 /usr/local/bin/python3 /Library/Developer/CommandLineTools/usr/bin/python3
if [ -n "$found" ]; then
    show_path python "$found"
    probe python.version "$found" --version
else
    printf 'python.status=not-found-in-PATH-or-checked-locations exit_code=NA\n'
    ready=0
fi
find_tool docker /Applications/Docker.app/Contents/Resources/bin/docker /opt/homebrew/bin/docker /usr/local/bin/docker
if [ -n "$found" ]; then
    docker_bin=$found
    show_path docker "$docker_bin"
    probe docker.cli "$docker_bin" --version
    if [ "$code" -eq 0 ]; then
        probe docker.compose "$docker_bin" compose version
        # Resolve precedence without revealing endpoint or context names.
        if [ -n "${DOCKER_CONTEXT-}" ]; then
            endpoint=$("$docker_bin" context inspect "$DOCKER_CONTEXT" --format '{{.Endpoints.docker.Host}}' 2>/dev/null)
            endpoint_code=$?
        elif [ -n "${DOCKER_HOST-}" ]; then
            endpoint=$DOCKER_HOST
            endpoint_code=0
        else
            endpoint=$("$docker_bin" context inspect --format '{{.Endpoints.docker.Host}}' 2>/dev/null)
            endpoint_code=$?
        fi
        printf 'docker.target_resolution.exit_code=%s\n' "$endpoint_code"
        case "$endpoint_code:$endpoint" in
            0:unix://*)
                printf 'docker.target=selected-local-unix-socket\n'
                probe docker.daemon "$docker_bin" info --format '{{.ServerVersion}}'
                ;;
            *)
                printf 'docker.daemon.status=not-run-nonlocal-or-unresolved-target exit_code=NA\n'
                ready=0
                ;;
        esac
    else
        printf 'docker.compose.status=not-run-cli-failed exit_code=NA\n'
        printf 'docker.daemon.status=not-run-cli-failed exit_code=NA\n'
    fi
else
    printf 'docker.cli.status=not-found-in-PATH-or-checked-locations exit_code=NA\n'
    printf 'docker.compose.status=not-run-cli-unavailable exit_code=NA\n'
    printf 'docker.daemon.status=not-run-cli-unavailable exit_code=NA\n'
    ready=0
fi
printf 'postgres.connection.status=not-run-no-project-target exit_code=NA\n'
if [ "$ready" -eq 1 ]; then
    printf 'diagnostic.exit_code=0\n'
    exit 0
fi
printf 'diagnostic.exit_code=1\n'
exit 1
