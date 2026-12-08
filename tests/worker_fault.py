"""Verifier-only fixed fault images, never part of the registered statistics image."""
import sys
import time
from pathlib import Path

mode = sys.argv[1]
if mode == 'timeout':
    time.sleep(60)
elif mode == 'exit':
    raise SystemExit(17)
elif mode == 'corrupt':
    Path('/output/summary.json').write_text('{broken')
elif mode == 'late':
    import runpy
    time.sleep(2)
    sys.argv = ['stats_cli.py', *sys.argv[2:]]
    runpy.run_path('/app/stats_cli.py', run_name='__main__')
else:
    raise SystemExit(2)
