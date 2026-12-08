"""Verifier-only permission fault around the real unmodified Worker execution path."""
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from worker import runtime
from worker.main import Worker

config = json.loads(Path(sys.argv[1]).read_text())
original = runtime.create


def denied_output(attempt, settings):
    original(attempt, settings)
    if len(sys.argv) > 2 and sys.argv[2] == 'nonretry':
        (runtime.output_path(settings, attempt) / 'preexisting.txt').write_text('synthetic preexisting output')
    else:
        runtime.output_path(settings, attempt).chmod(0o555)


runtime.create = denied_output
print(json.dumps(Worker(config).run_once()), flush=True)
