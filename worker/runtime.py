"""Fixed statistics container adapter shared by executor and local control checks."""
import json
import os
from pathlib import Path
import subprocess
from datetime import datetime, timezone
import tempfile
from worker.storage import LOG_LIMIT, publish_log

DOCKER = ['docker', '--context', 'desktop-linux']


def deadline_exceeded(observation, limit):
    """Use container execution time, including a delayed Docker start response."""
    state = observation['State']
    started = datetime.fromisoformat(state['StartedAt'].replace('Z', '+00:00'))
    # Never compare the Mac host clock with the Docker VM clock.
    end_timestamp = observation['ObservedAt'] if state['Running'] else state['FinishedAt']
    ended = datetime.fromisoformat(end_timestamp.replace('Z', '+00:00'))
    if started.year < 2000 or started.tzinfo is None or ended.tzinfo is None or ended < started:
        raise ValueError('invalid execution timestamps')
    return (ended - started).total_seconds() >= limit


def command(args, timeout=30):
    try:
        proc = subprocess.run(DOCKER + args, capture_output=True, text=True, timeout=timeout)
    except (OSError, subprocess.TimeoutExpired):
        record(args, None, '', 'command unavailable or timed out')
        raise
    record(args, proc.returncode, proc.stdout, proc.stderr)
    if proc.returncode:
        raise RuntimeError(f'Docker {args[0]} failed with exit {proc.returncode}')
    return proc.stdout


def record(args, code, out, err):
    location = os.environ.get('RESEARCHDOCK_EXECUTION_LOG')
    if not location:
        return
    if args[0] == 'inspect' and code == 0:
        try:
            data = json.loads(out)[0]
            out = json.dumps({key: data[key] for key in ('Id', 'Image', 'State')})
        except (ValueError, KeyError, IndexError):
            out = '<unparseable inspect output>'
    text = json.dumps(dict(argv=DOCKER + args, exit_code=code, stdout=out, stderr=err,
                           at=datetime.now().astimezone().isoformat()))
    root = str(Path(__file__).resolve().parents[1])
    text = text.replace(root, '<REPO>').replace(str(Path.home()), '<HOME>')
    with Path(location).open('a') as handle:
        handle.write(text + '\n')


def name(attempt):
    return 'researchdock-attempt-' + attempt['id']


def inspect(attempt, config):
    # Sample the same Engine clock before inspection: elapsed time is a lower
    # bound while running, and a subsequent timely exit cannot be called late.
    observed_at = command(['info', '--format', '{{.SystemTime}}']).strip()
    data = json.loads(command(['inspect', name(attempt)]))[0]
    data['ObservedAt'] = observed_at
    labels = data['Config']['Labels']
    if (labels.get('researchdock.attempt') != attempt['id']
            or labels.get('researchdock.deployment') != config['deployment']
            or data['Image'] != config['image']):
        raise ValueError('container ownership/image mismatch')
    mounts = {item['Destination']: item for item in data['Mounts']}
    if (set(mounts) != {'/input.csv', '/output'}
            or mounts['/input.csv']['RW'] or not mounts['/output']['RW']
            or mounts['/input.csv']['Source'] != str(Path(config['dataset']).resolve())
            or mounts['/output']['Source'] != str(output_path(config, attempt).resolve())
            or data['Config']['User'].split(':')[0] in ('', '0', 'root')
            or data['HostConfig']['NetworkMode'] != 'none'
            or not data['HostConfig']['ReadonlyRootfs']):
        raise ValueError('container mount or isolation mismatch')
    request = attempt.get('request')
    if request and (data['HostConfig']['NanoCpus'] != request['cpu'] * 1_000_000_000
                    or data['HostConfig']['Memory'] != request['memory_mb'] * 1024 * 1024
                    or data['HostConfig']['MemorySwap'] != request['memory_mb'] * 1024 * 1024
                    or data['Config']['Cmd'] != ['--input', '/input.csv', '--output-dir', '/output']):
        raise ValueError('container resource or command mismatch')
    return data


def output_path(config, attempt):
    return Path(config['artifacts']) / attempt['job_id'] / attempt['id']


def create(attempt, config):
    directory = output_path(config, attempt)
    directory.mkdir(parents=True, exist_ok=False)
    request = attempt['request']
    if os.getuid() == 0:
        raise ValueError('non-root host identity required')
    command(['create', '--name', name(attempt), '--label', 'researchdock.attempt=' + attempt['id'],
             '--label', 'researchdock.deployment=' + config['deployment'],
             '--network', 'none', '--read-only', '--cap-drop', 'ALL',
             '--security-opt', 'no-new-privileges', '--pids-limit', '64',
             '--user', f'{os.getuid()}:{os.getgid()}',
             '--cpus', str(request['cpu']), '--memory', f"{request['memory_mb']}m",
             '--memory-swap', f"{request['memory_mb']}m",
             '--mount', f"type=bind,src={Path(config['dataset']).resolve()},dst=/input.csv,readonly",
             '--mount', f'type=bind,src={directory.resolve()},dst=/output',
             config['image'], '--input', '/input.csv', '--output-dir', '/output'])


def terminate(attempt, config):
    data = inspect(attempt, config)
    if data['State']['Running']:
        command(['kill', name(attempt)])
    data = inspect(attempt, config)
    if data['State']['Running'] or data['State']['Status'] not in ('exited', 'dead'):
        raise RuntimeError('container termination not confirmed')
    return data


def capture_log(attempt, config):
    """Capture task output only; never expose executor/control logs or credentials."""
    try:
        with tempfile.TemporaryFile() as output:
            proc = subprocess.run(DOCKER + ['logs', name(attempt)], stdout=output,
                                  stderr=subprocess.STDOUT, timeout=10)
            output.seek(0)
            raw = output.read(LOG_LIMIT + 1)
        record(['logs', name(attempt)], proc.returncode, '', '')
        if proc.returncode:
            publish_log(config, attempt, 'Container log capture unavailable.', complete=False)
        else:
            publish_log(config, attempt, raw[:LOG_LIMIT].decode('utf-8', errors='replace'),
                        truncated=len(raw) > LOG_LIMIT)
    except (OSError, ValueError, subprocess.TimeoutExpired):
        # Logging availability never changes state/lease/reservation semantics.
        try:
            publish_log(config, attempt, 'Container log capture incomplete.', complete=False)
        except (OSError, ValueError):
            pass  # Reader explicitly reports missing logs.
