"""Test-only start barrier around the actual independent Worker entrypoint."""
import json
from pathlib import Path
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from worker.main import Worker

config, ready, gate = map(Path, sys.argv[1:])
ready.touch(exist_ok=False)
deadline = time.monotonic() + 20
while not gate.exists():
    if time.monotonic() > deadline:
        raise RuntimeError('worker start barrier timed out')
    time.sleep(0.01)
print(json.dumps(Worker(json.loads(config.read_text())).run_once()), flush=True)
