"""Bounded cgroup-v2 and mount probe used only by local acceptance."""
import json
import multiprocessing as mp
import os
import platform
from pathlib import Path
import sys
import time


def burn():
    until = time.monotonic() + 3
    while time.monotonic() < until:
        pass


mode = sys.argv[1]
assert os.getuid() != 0
if mode == "mounts":
    try:
        with open("/input/data.csv", "a") as handle:
            handle.write("unexpected-write\n")
    except OSError:
        pass
    else:
        raise AssertionError("input is writable")
    target = Path("/output/probe.txt")
    target.write_text("persistent\n")
    assert sys.version_info[:2] == (3, 13)
    print(json.dumps({"uid": os.getuid(), "gid": os.getgid(), "input_write_denied": True,
                      "python": platform.python_version(), "architecture": platform.machine()}))
elif mode == "cpu":
    cgroup = Path("/sys/fs/cgroup")
    quota, period = (cgroup / "cpu.max").read_text().split()
    assert int(quota) / int(period) == 1
    assert int((cgroup / "memory.max").read_text()) == 268435456
    def throttles():
        return dict(line.split() for line in (cgroup / "cpu.stat").read_text().splitlines())
    before = int(throttles()["nr_throttled"])
    children = [mp.Process(target=burn) for _ in range(2)]
    for child in children:
        child.start()
    for child in children:
        child.join(6)
        if child.is_alive():
            child.terminate()
            child.join(2)
        assert child.exitcode == 0
    after = int(throttles()["nr_throttled"])
    assert after > before, "no observed CPU throttling; do not claim enforcement"
    print(json.dumps({"cpu_max": [quota, period], "memory_max": 268435456, "throttled_periods_delta": after - before}))
elif mode == "memory":
    # Bounded to 384 MiB requested, under a 256 MiB cgroup with no extra swap.
    allocations = []
    for _ in range(384):
        block = bytearray(1024 * 1024)
        block[::4096] = b"x" * 256  # Fault in every page; do not test lazy reservation only.
        allocations.append(block)
    raise AssertionError("memory allocation exceeded limit without OOM")
elif mode == "timeout":
    time.sleep(60)
else:
    raise ValueError("unknown probe mode")
