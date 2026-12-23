"""Owned local HTTP container adapter; never accept arbitrary Docker arguments."""
from datetime import datetime, timezone
import ipaddress
import json
import os
import re
from pathlib import Path
import subprocess
from urllib.request import urlopen
from urllib.error import HTTPError

DOCKER = ['docker', '--context', 'desktop-linux']

def now():
    return datetime.now(timezone.utc).isoformat()

def command(args, timeout=8):
    stamp = now()
    try:
        result = subprocess.run(DOCKER + args, capture_output=True, timeout=timeout, text=True)
    except (OSError, subprocess.TimeoutExpired) as error:
        record(args, None, stamp, error=type(error).__name__)
        raise
    record(args, result.returncode, stamp)
    if result.returncode:
        raise RuntimeError('Docker command failed: ' + args[0])
    return result.stdout


def record(args, code, started, error=None):
    location = os.environ.get('RESEARCHDOCK_SERVICE_EXECUTION_LOG')
    if not location:
        return
    # No raw inspect environment, credentials or unrestricted command output.
    if args[:3] == ['network', 'inspect', '--format']:
        # The subnet check includes unrelated networks. Keep only the projection and count.
        args = [*args[:4], f'<network-count={len(args[4:])}>']
    safe = []
    hidden = False
    for arg in args:
        if hidden:
            safe.append('<approved-config-value>'); hidden = False
        else:
            safe.append(str(arg)); hidden = arg == '--env'
    entry = dict(started=started, ended=now(), argv=DOCKER + safe,
                 exit_code=code, error_type=error)
    with Path(location).open('a') as handle:
        handle.write(json.dumps(entry) + '\n')


def name(a):
    return 'researchdock-service-' + a['runtime_id']

def network(a):
    return name(a) + '-network'

def labels(a):
    return {'researchdock.deployment': a['deployment'], 'researchdock.service': a['service_id'],
            'researchdock.runtime': a['runtime_id'], 'researchdock.revision': a['revision_id'],
            'researchdock.generation': str(a['runtime_generation'])}

def available_subnet():
    ids = command(['network', 'ls', '--format', '{{.ID}}']).split()
    if not ids:
        raise RuntimeError('Network inventory unavailable')
    template = '{{range .IPAM.Config}}{{if .Subnet}}{{println .Subnet}}{{end}}{{end}}'
    subnets = command(['network', 'inspect', '--format', template, *ids])
    used = [ipaddress.ip_network(value) for value in subnets.split()]
    for i in range(256):
        candidate = ipaddress.ip_network(f'10.204.{i}.0/28')
        if not any(candidate.overlaps(n) for n in used if n.version == 4):
            return str(candidate)
    raise RuntimeError('No available Service subnet')


def create(a, config):
    subnet = available_subnet()
    opts = [v for k, v in labels(a).items() for v in ('--label', k + '=' + v)]
    command(['network', 'create', '--subnet', subnet] + opts + [network(a)])
    return command(['create', '--name', name(a), '--network', network(a), '--publish', '127.0.0.1::8080',
        '--cpus', str(a['cpu']), '--memory', str(a['memory_mb']) + 'm', '--memory-swap', str(a['memory_mb']) + 'm',
        '--pids-limit', '64', '--read-only', '--cap-drop', 'ALL', '--security-opt', 'no-new-privileges',
        '--restart', 'no', '--env', 'SERVICE_MESSAGE=' + a['configuration']['message']] + opts + [a['image']]).strip()

def inspect(a, config):
    data = json.loads(command(['inspect', name(a)]))[0]
    host = data['HostConfig']; cfg = data['Config']
    if (any(cfg['Labels'].get(k) != v for k, v in labels(a).items()) or data['Image'] != a['image']
            or (a.get('container_id') and data['Id']!=a['container_id'])):
        raise ValueError('Service identity mismatch')
    if (host['NetworkMode'] != network(a) or not host['ReadonlyRootfs'] or host['Privileged']
            or data['Mounts'] or cfg['User'] != '10001:10001'
            or host['NanoCpus'] != a['cpu'] * 1000000000 or host['Memory'] != a['memory_mb'] * 1048576
            or host['MemorySwap'] != host['Memory'] or host['RestartPolicy']['Name'] != 'no'
            or host['PidsLimit'] != 64 or 'ALL' not in host['CapDrop'] or host.get('CapAdd')
            or not any(x.startswith('no-new-privileges') for x in (host.get('SecurityOpt') or []))
            or cfg.get('Entrypoint') != ['python', '/app/server.py'] or cfg.get('Cmd') not in (None, [])):
        raise ValueError('Service isolation mismatch')
    bindings = host['PortBindings'].get('8080/tcp') or []
    if len(bindings) != 1 or bindings[0]['HostIp'] != '127.0.0.1':
        raise ValueError('Service port isolation mismatch')
    actual = data['NetworkSettings']['Ports'].get('8080/tcp') or []
    port = int(actual[0]['HostPort']) if actual else None
    state = data['State']
    return dict(container_id=data['Id'], state='RUNNING' if state['Running'] else ('CREATED' if state['Status'] == 'created' else 'EXITED'),
                exit_code=state['ExitCode'], sampled_at=now(), port=port,
                started_at=state['StartedAt'], finished_at=state['FinishedAt'],identity=labels(a))

def pinned_id(a):
    identity = a.get('container_id')
    if not isinstance(identity, str) or not re.fullmatch('[0-9a-f]{64}', identity):
        raise ValueError('Missing immutable Service container ID')
    return identity


def verify_creation(a, config, created_id):
    if a.get('container_id') not in (None, created_id):
        raise ValueError('Cannot replace a pinned Service container')
    expected = dict(a, container_id=created_id)
    pinned_id(expected)
    observed = inspect(expected, config)
    if observed['state'] != 'CREATED':
        raise ValueError('Unexpected Service creation state')
    return observed


def start_target(a, config, created_id):
    identity = pinned_id(a)
    if identity != created_id or inspect(a, config)['state'] != 'CREATED':
        raise ValueError('Service start identity or state changed')
    return identity


def proxy_url(a, config):
    obs = inspect(a, config)
    if obs['state'] != 'RUNNING' or not obs['port']:
        raise ValueError('Service not running')
    return 'http://127.0.0.1:' + str(obs['port'])

def probe(a, config):
    stamp = now()
    # Engine/identity uncertainty is established before any HTTP classification.
    url = proxy_url(a, config) + '/healthz'
    try:
        with urlopen(url, timeout=1) as response:
            raw = response.read(1024); status = response.status
        try:
            body = json.loads(raw)
            outcome = 'HTTP_OK' if body == {'ok': True, 'revision': a['version']} else 'INVALID_RESPONSE'
        except (ValueError, UnicodeError):
            outcome = 'INVALID_RESPONSE'
    except HTTPError as exc:
        outcome, status = 'HTTP_STATUS_FAILED', exc.code
    except TimeoutError:
        outcome, status = 'HTTP_TIMEOUT', None
    except OSError:
        outcome, status = 'HTTP_STATUS_FAILED', None
    return dict(outcome=outcome, http_status=status, checked_at=stamp)


def fixture_flag(a, config, flag):
    folder = config.get('fixture_dir')
    return bool(folder and (Path(folder) / (a['runtime_id'] + '.' + flag)).is_file())

def logs(a, config, complete=False):
    if fixture_flag(a, config, 'fail_logs'):
        raise RuntimeError('Private log capture fixture')
    raw = command(['logs', '--tail', '200', pinned_id(a)], timeout=8)
    encoded = raw.encode()[-65536:]
    return dict(text=encoded[-8192:].decode(errors='replace'), truncated=len(raw.encode()) > 8192,
                complete=complete, captured_at=now(), error=None)

def cleanup(a, config, on_exit=None):
    pinned_id(a)
    before = inspect(a, config)
    if before['state'] == 'RUNNING':
        command(['stop', '--time', '5', before['container_id']], timeout=7)
    stopped = inspect(a, config)
    if stopped['state'] not in ('EXITED', 'CREATED'):
        raise ValueError('Service exit unconfirmed')
    if on_exit: on_exit(stopped)
    net = json.loads(command(['network', 'inspect', network(a)]))[0]
    if any(net['Labels'].get(k) != v for k,v in labels(a).items()):
        raise ValueError('Network ownership mismatch')
    command(['rm', stopped['container_id']])
    command(['network', 'rm', net['Id']])
    proof = dict(drained=True, container_ids=[stopped['container_id']], exit_observations=[stopped],
                 network_names=[network(a)], removed=True, sampled_at=now())
    verify_cleanup(a, proof, config)
    return proof

def verify_cleanup(a, proof, config):
    if proof.get('network_names') != [network(a)] or len(proof.get('container_ids', [])) != 1:
        raise ValueError('Cleanup identity missing')
    exits = proof.get('exit_observations', [])
    if len(exits) != 1 or exits[0].get('identity') != labels(a) or exits[0].get('container_id') != proof['container_ids'][0] or exits[0].get('state') not in ('EXITED', 'CREATED'):
        raise ValueError('Exit proof missing')
    # Successful inventories, not inspect errors, establish absence.
    containers = command(['ps', '-a', '--no-trunc', '--format', '{{.ID}} {{.Names}}']).splitlines()
    if any(line.split()[0] in proof['container_ids'] or line.split()[1] == name(a) for line in containers):
        raise ValueError('Service container remains')
    if network(a) in command(['network', 'ls', '--format', '{{.Name}}']).splitlines():
        raise ValueError('Service network remains')
    return proof
