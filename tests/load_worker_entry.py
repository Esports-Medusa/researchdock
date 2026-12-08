"""Two standalone drivers of unchanged Worker.run_once; no retry on errors."""
import json
from pathlib import Path
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from load_http import traced_open
from worker.main import Worker
import worker.main as implementation

config = json.loads(Path(sys.argv[1]).read_text())
ready, gate, events = map(Path, sys.argv[2:5])
limit = int(sys.argv[5])
worker = Worker(config)
calls = 0


def instrumented(request, timeout=10):
    global calls
    calls += 1
    return traced_open(request, timeout, events, {'worker':ready.name, 'call':calls})


implementation.urlopen = instrumented
original = worker.execute
first = True


def execute(attempt):
    global first
    if first:
        first = False
        ready.write_text(json.dumps({'job_id':attempt['job_id'], 'attempt_id':attempt['id']}))
        deadline = time.monotonic() + 20
        while not gate.exists():
            if time.monotonic() > deadline:
                raise RuntimeError('initial capacity barrier timed out')
            time.sleep(0.01)
    return original(attempt)


worker.execute = execute
try:
    for index in range(limit):
        result = worker.run_once()
        print(json.dumps(result), flush=True)
        if result['status'] == 'IDLE':
            break
    else:
        raise RuntimeError('driver claim bound exceeded')
except Exception as exc:
    print(json.dumps({'status':'UNRESOLVED','exception_type':type(exc).__name__}), flush=True)
    raise SystemExit(1)
