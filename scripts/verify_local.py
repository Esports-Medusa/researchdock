"""P1-06/P1-07 acceptance runner. Standard library; never a model evaluation."""
import csv
from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import subprocess
import sys
import time
import uuid

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from verifier_safety import owned_container, stop_owned_container

FIXTURES = ROOT / "tests/fixtures/statistics"
INPUTS = ("valid.csv", "empty.csv", "missing_value.csv", "nonnumeric.csv")


def fixture_files():
    files = [FIXTURES / name for name in INPUTS]
    missing = [p.name for p in files if not p.is_file() or p.is_symlink()]
    if missing:
        raise RuntimeError("missing or unsafe statistics fixtures: " + ", ".join(missing))
    return files


BASE = "python:3.13-slim-bookworm"
CLI = ROOT / "tasks/statistics/stats_cli.py"
RUN_ID = datetime.now().astimezone().strftime("local-%Y%m%dT%H%M%S") + "-" + uuid.uuid4().hex[:8]
RUN = ROOT / "runs" / RUN_ID
DOCKER = ["docker", "--context", "desktop-linux"]
EXPECTED = {"groups": [
    {"group": "alpha", "count": 2, "mean": 2.0, "min": 1.0, "max": 3.0},
    {"group": "beta", "count": 2, "mean": 4.0, "min": 2.0, "max": 6.0},
]}


def stamp():
    return datetime.now().astimezone().isoformat()


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def require(condition, message):
    if not condition:
        raise AssertionError(message)


class Verification:
    def __init__(self):
        self.fixtures = fixture_files()
        RUN.mkdir(parents=True, exist_ok=False)
        self.commands = []
        self.checks = []
        self.owned = {}
        self.record = {"run_id": RUN_ID, "purpose": "P1-06/P1-07 local acceptance; not candidate evaluation",
                       "started": stamp(), "status": "RUNNING", "python": platform.python_version(),
                       "host": {"system": platform.system(), "architecture": platform.machine()},
                       "commands": self.commands, "checks": self.checks,
                       "limits": {"cpus": 1, "memory_bytes": 268435456, "task_timeout_s": 30},
                       "input_policy": "synthetic only", "base_tag": BASE}
        sources = [CLI, ROOT / "tasks/statistics/Dockerfile", ROOT / "tasks/statistics/.dockerignore",
                   ROOT / "scripts/verify_local.py", ROOT / "scripts/verify_local.sh",
                   ROOT / "scripts/container_probe.py", ROOT / "tests/test_statistics.py"]
        sources += [ROOT / "scripts/verifier_safety.py", *self.fixtures]
        self.record["source_sha256"] = {str(p.relative_to(ROOT)): digest(p) for p in sources}
        self.save()

    def redact(self, text):
        return str(text).replace(str(ROOT), "<REPO>").replace(str(Path.home()), "<HOME>")

    def save(self):
        (RUN / "results.json").write_text(self.redact(json.dumps(self.record, indent=2)) + "\n")

    def command(self, args, expected=0, timeout=30, private_output=False):
        started = stamp()
        begin = time.monotonic()
        try:
            process = subprocess.run([str(x) for x in args], cwd=ROOT, text=True,
                                     stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=timeout)
            code, out, err = process.returncode, process.stdout, process.stderr
        except subprocess.TimeoutExpired as exc:
            code, out, err = None, "", "CLI timeout; container state must be reconciled separately"
        except OSError as exc:
            code, out, err = None, "", f"{type(exc).__name__}: {exc}"
        number = len(self.commands) + 1
        output = f"{number:04d}.stdout.txt"
        errors = f"{number:04d}.stderr.txt"
        (RUN / output).write_text("<endpoint omitted>\n" if private_output else self.redact(out))
        (RUN / errors).write_text("<endpoint diagnostic omitted>\n" if private_output else self.redact(err))
        self.commands.append({"argv": [self.redact(x) for x in args], "cwd": ".", "started": started,
                              "ended": stamp(), "elapsed_s": round(time.monotonic() - begin, 3),
                              "exit_code": code, "stdout": output, "stderr": errors})
        self.save()
        if expected is not None:
            require(code == expected, f"command {number}: expected {expected}, got {code}; see {errors}")
        return code, out, err

    def check(self, name, operation):
        started = stamp()
        try:
            operation()
        except Exception as exc:
            self.checks.append({"name": name, "status": "FAILED_OR_BLOCKED", "started": started,
                                "ended": stamp(), "reason": self.redact(f"{type(exc).__name__}: {exc}")})
            print(f"{name}: FAILED_OR_BLOCKED", flush=True)
            self.save()
            return False
        self.checks.append({"name": name, "status": "PASSED", "started": started, "ended": stamp()})
        print(f"{name}: PASSED", flush=True)
        self.save()
        return True

    def output(self, name):
        path = RUN / name
        path.mkdir(mode=0o700)
        return path

    def validate(self, output):
        require({p.name for p in output.iterdir()} == {"summary.json", "summary.csv", "_SUCCESS.json"}, "missing/residual files")
        require(json.loads((output / "summary.json").read_text()) == EXPECTED, "JSON mismatch")
        with (output / "summary.csv").open(newline="") as handle:
            require(list(csv.reader(handle)) == [["group", "count", "mean", "min", "max"],
                                                ["alpha", "2", "2.0", "1.0", "3.0"],
                                                ["beta", "2", "4.0", "2.0", "6.0"]], "CSV mismatch")
        marker = json.loads((output / "_SUCCESS.json").read_text())
        require(marker == {"schema_version": 1, "sha256": {name: digest(output / name) for name in ("summary.json", "summary.csv")}}, "invalid completion marker")
        return {p.name: digest(p) for p in output.iterdir()}

    def prepare_inputs(self):
        directory = self.output("inputs")
        for source in self.fixtures:
            (directory / source.name).write_bytes(source.read_bytes())
        extra = {"duplicate": "group,value,value\na,1,2\n", "extra": "group,value,x\na,1,2\n",
                 "missing_cell": "group,value\na\n", "empty_group": "group,value\n,1\n",
                 "nonfinite": "group,value\na,NaN\n", "malformed": 'group,value\n"unterminated,1\n'}
        for name, content in extra.items():
            (directory / f"{name}.csv").write_text(content)
        self.inputs = sorted(directory.glob("*.csv"))
        self.input_hashes = {p.name: digest(p) for p in self.inputs}
        self.record["input_sha256"] = self.input_hashes

    def host(self):
        require(sys.prefix != sys.base_prefix and sys.version_info[:2] == (3, 13), "project Python 3.13 venv required")
        self.command([sys.executable, "-m", "unittest", "discover", "-s", "tests", "-p", "test_statistics.py"])
        valid = RUN / "inputs/valid.csv"
        first = None
        for index in range(2):
            output = self.output(f"host-valid-{index}")
            command = [sys.executable, CLI, "--input", valid, "--output-dir", output]
            self.command(command)
            hashes = self.validate(output)
            require(first is None or first == hashes, "nondeterministic host output")
            first = hashes
            self.command(command, expected=1)
            require(self.validate(output) == hashes, "repeat overwrote output")
        for source in self.inputs:
            if source.name == "valid.csv":
                continue
            output = self.output("host-" + source.stem)
            _, _, err = self.command([sys.executable, CLI, "--input", source, "--output-dir", output], expected=2)
            require(bool(err) and not list(output.iterdir()), "invalid input left output or no diagnostic")
        output = self.output("host-missing-file")
        self.command([sys.executable, CLI, "--input", RUN / "absent.csv", "--output-dir", output], expected=1)
        require(not list(output.iterdir()), "I/O error left output")
        self.command([sys.executable, CLI, "--input", valid, "--output-dir", RUN / "absent-output"], expected=1)
        require(self.input_hashes == {p.name: digest(p) for p in self.inputs}, "source input changed")
        self.host_hashes = first

    def pull_base(self):
        """Retry only the observed registry-token EOF; retain every attempt."""
        attempts = self.record.setdefault("base_pull_attempts", [])
        for attempt in range(1, 4):
            code, _, error = self.command(
                DOCKER + ["pull", "--platform", "linux/arm64", BASE],
                expected=None, timeout=600)
            token_eof = (code == 1 and "failed to fetch oauth token" in error.lower()
                         and error.rstrip().endswith(": EOF"))
            retry = token_eof and attempt < 3
            attempts.append({"attempt": attempt, "command_number": len(self.commands),
                             "exit_code": code, "registry_token_eof": token_eof,
                             "retry_delay_s": 2 * attempt if retry else 0})
            self.save()
            if code == 0:
                return
            if not retry:
                raise AssertionError(
                    f"base pull failed: command {len(self.commands)}, exit {code}; "
                    "see numbered stderr. Registry-token EOF does not prove a "
                    "credential error; persistent failure needs Docker Desktop "
                    "network/proxy-path investigation. No image gate was skipped.")
            time.sleep(2 * attempt)

    def setup_docker(self):
        require(os.getuid() != 0, "run verification as an ordinary host user")
        # Explicitly select the user's stated local context, without changing global config.
        _, endpoint, _ = self.command(["docker", "context", "inspect", "desktop-linux", "--format", "{{if .Endpoints.docker.Host}}configured{{end}}"])
        require(endpoint.strip() == "configured", "desktop-linux endpoint missing")
        # Do not log endpoints or full configuration. Validate in a separate captured call.
        code, target, _ = self.command(["docker", "context", "inspect", "desktop-linux", "--format", "{{.Endpoints.docker.Host}}"], timeout=10, private_output=True)
        self.record["docker_target"] = {"inspection_exit_code": code, "local_unix": target.startswith("unix://")}
        self.save()
        require(code == 0 and target.startswith("unix://"), "refusing nonlocal Docker endpoint")
        self.command(DOCKER + ["version", "--format", "{{.Client.Version}} {{.Server.Version}} {{.Server.Os}}/{{.Server.Arch}}"])
        self.command(DOCKER + ["compose", "version"])
        self.pull_base()
        _, text, _ = self.command(DOCKER + ["image", "inspect", BASE, "--format", '{{json .RepoDigests}}'])
        digests = json.loads(text)
        require(bool(digests), "base image has no immutable repo digest")
        pinned = digests[0]
        self.record["base_digest"] = pinned
        self.command(DOCKER + ["image", "inspect", BASE, "--format", "{{.Id}} {{.Os}}/{{.Architecture}}"])
        self.image = "researchdock-statistics:" + RUN_ID
        self.command(DOCKER + ["build", "--platform", "linux/arm64", "--build-arg", "BASE_IMAGE=" + pinned,
                               "--tag", self.image, "tasks/statistics"], timeout=600)
        _, text, _ = self.command(DOCKER + ["image", "inspect", self.image, "--format", "{{.Id}} {{.Os}}/{{.Architecture}} {{.Config.User}}"])
        parts = text.strip().split()
        require(parts[1:] == ["linux/arm64", "10001:10001"], "image architecture/default user mismatch")
        self.record["task_image"] = {"tag": self.image, "id": parts[0]}
        self.image = parts[0]
        self.save()

    def inspect(self, name):
        _, text, _ = self.command(DOCKER + ["inspect", name, "--format", '{{json .State}}'])
        return json.loads(text)

    def remove(self, name):
        identity = stop_owned_container(self.command, DOCKER, self.owned[name] or name,
                                        "researchdock.validation", RUN_ID, remove=True)
        _, remaining, _ = self.command(DOCKER + ["ps", "-a", "--filter", "id=" + identity, "--format", "{{.ID}}"])
        require(not remaining.strip(), "container still exists")
        del self.owned[name]

    def container(self, name, output, source=None, probe=None, seconds=30):
        name = RUN_ID + "-" + name
        command = DOCKER + ["create", "--name", name, "--label", "researchdock.validation=" + RUN_ID,
                            "--platform", "linux/arm64", "--network", "none", "--cpus", "1", "--memory", "256m",
                            "--memory-swap", "256m", "--pids-limit", "64", "--user", f"{os.getuid()}:{os.getgid()}",
                            "--mount", f"type=bind,src={output},dst=/output"]
        if source:
            command += ["--mount", f"type=bind,src={source},dst=/input/data.csv,readonly"]
        if probe:
            command += ["--mount", f"type=bind,src={ROOT / 'scripts/container_probe.py'},dst=/probe.py,readonly", "--entrypoint", "python"]
        command += [self.image]
        command += ["/probe.py", probe] if probe else ["--input", "/input/data.csv", "--output-dir", "/output"]
        self.owned[name] = None  # Reconcile ambiguous creation by label before cleanup.
        _, created, _ = self.command(command)
        require(re.fullmatch("[0-9a-f]{64}", created.strip()), "container ID missing")
        identity = self.owned[name] = created.strip()
        owned_container(self.command, DOCKER, identity, "researchdock.validation", RUN_ID)
        _, config, _ = self.command(DOCKER + ["inspect", identity, "--format", '{{.HostConfig.NanoCpus}} {{.HostConfig.Memory}} {{.HostConfig.MemorySwap}} {{.Config.User}}'])
        require(config.strip() == f"1000000000 268435456 268435456 {os.getuid()}:{os.getgid()}", "resource/user config mismatch")
        self.command(DOCKER + ["start", identity])
        deadline = time.monotonic() + seconds
        timed_out = False
        while self.inspect(identity)["Running"]:
            if time.monotonic() >= deadline:
                timed_out = True
                self.command(DOCKER + ["kill", identity])
                break
            time.sleep(0.2)
        state = self.inspect(identity)
        require(not state["Running"] and state["Status"] == "exited", "container termination UNKNOWN")
        _, wait, _ = self.command(DOCKER + ["wait", identity], timeout=10)
        require(int(wait.strip()) == state["ExitCode"], "wait/inspect exit mismatch")
        _, out, err = self.command(DOCKER + ["logs", identity])
        self.record.setdefault("containers", []).append({"name": name, "exit_code": state["ExitCode"],
            "oom_killed": state["OOMKilled"], "timed_out": timed_out, "termination_confirmed": True})
        self.save()
        self.remove(name)
        return state, timed_out, out, err

    def containers(self):
        valid = RUN / "inputs/valid.csv"
        first = None
        for index in range(2):
            output = self.output(f"container-valid-{index}")
            state, timeout, _, _ = self.container(f"valid-{index}", output, valid)
            require(state["ExitCode"] == 0 and not timeout, "valid container failed")
            hashes = self.validate(output)  # Container is already removed.
            require(first is None or first == hashes, "container nondeterminism")
            require(hashes == self.host_hashes, "host/container mismatch")
            first = hashes
            state, timeout, _, err = self.container(f"existing-{index}", output, valid)
            require(state["ExitCode"] == 1 and not timeout and err, "existing output not refused")
            require(self.validate(output) == hashes, "existing output changed")
        for source in self.inputs:
            if source.name == "valid.csv":
                continue
            output = self.output("container-" + source.stem)
            state, timeout, _, err = self.container(source.stem, output, source)
            require(state["ExitCode"] == 2 and not timeout and err and not list(output.iterdir()), "invalid container input contract failed")
        output = self.output("mount-probe")
        state, timeout, out, _ = self.container("mounts", output, valid, "mounts")
        require(state["ExitCode"] == 0 and not timeout and json.loads(out)["uid"] != 0, "mount/identity probe failed")
        self.record["container_runtime"] = json.loads(out)
        self.save()
        require((output / "probe.txt").read_text() == "persistent\n", "persistent output lost")
        require(self.input_hashes == {p.name: digest(p) for p in self.inputs}, "input hash changed")

    def resources(self):
        state, timeout, out, _ = self.container("cpu", self.output("cpu-probe"), probe="cpu", seconds=15)
        require(state["ExitCode"] == 0 and not timeout and json.loads(out)["throttled_periods_delta"] > 0, "CPU enforcement not evidenced")
        state, timeout, _, _ = self.container("memory", self.output("memory-probe"), probe="memory", seconds=15)
        require(state["ExitCode"] == 137 and state["OOMKilled"] and not timeout, "memory enforcement not evidenced")

    def timeout(self):
        output = self.output("timeout-probe")
        state, expired, _, _ = self.container("timeout", output, probe="timeout", seconds=2)
        require(expired and state["ExitCode"] == 137 and not state["OOMKilled"], "timeout termination not evidenced")
        require(not list(output.iterdir()), "timeout left success-looking output")

    def cleanup(self):
        failures = []
        for name in sorted(self.owned):
            try:
                if self.owned[name]:
                    self.remove(name)
                    continue
                _, present, _ = self.command(DOCKER + ["ps", "-a", "--filter", "name=^/" + name + "$", "--format", "{{.Names}}"])
                if not present.strip():
                    del self.owned[name]
                else:
                    self.remove(name)
            except Exception as exc:
                failures.append(f"{name}: {type(exc).__name__}")
        require(not failures, "cleanup unresolved: " + "; ".join(failures))

    def run(self):
        try:
            self.prepare_inputs()
            host_ok = self.check("P1-06 host contracts and publication failures", self.host)
            docker_ok = self.check("P1-07 Docker setup and image identity", self.setup_docker)
            if host_ok and docker_ok:
                self.check("P1-07 container contracts, mounts and persistence", self.containers)
                self.check("P1-07 CPU and memory enforcement", self.resources)
                self.check("P1-07 timeout and confirmed termination", self.timeout)
            else:
                self.checks.append({"name": "P1-07 runtime gates", "status": "NOT_RUN", "reason": "host or Docker prerequisites failed"})
        except BaseException as exc:
            self.checks.append({"name": "runner", "status": "FAILED_OR_BLOCKED", "reason": type(exc).__name__})
        finally:
            self.check("owned-container cleanup", self.cleanup)
            passed = bool(self.checks) and all(c["status"] == "PASSED" for c in self.checks)
            self.record.update(status="PASSED" if passed else "FAILED_OR_BLOCKED", ended=stamp(), unresolved_containers=sorted(self.owned))
            self.save()
        print(f"{self.record['status']}: runs/{RUN_ID}/results.json", flush=True)
        return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(Verification().run())
