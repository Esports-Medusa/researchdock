"""Real local PostgreSQL/HTTP acceptance; isolated resources, retained evidence."""
from datetime import datetime
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import re
import secrets
import socket
import subprocess
import sys
import time
import uuid

from verifier_safety import owned_container, stop_owned_container

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
DOCKER = ["docker", "--context", "desktop-linux"]
GATES = ["project dependency environment", "isolated real PostgreSQL",
         "transactional migrations and restricted role", "database constraints",
         "API process startup", "submission, idempotency and owner permissions",
         "concurrent submissions on PostgreSQL", "API restart persistence",
         "owned process stop and data retention"]


class Run:
    def __init__(self):
        self.name = "researchdock-api-" + datetime.now().strftime("%Y%m%dT%H%M%S") + "-" + uuid.uuid4().hex[:8]
        self.folder = ROOT / "runs" / self.name
        self.private = ROOT / ".local/api-dev" / self.name
        self.folder.mkdir(parents=True)
        self.private.mkdir(parents=True, mode=0o700)
        self.passwords = [secrets.token_urlsafe(32) for _ in range(4)]
        self.api_process = None
        self.listener = None
        self.db_created = False
        self.db_id = None
        self.data = {"run_id": self.name, "started": self.now(), "status": "RUNNING",
                     "commands": [], "checks": [], "python": sys.version.split()[0],
                     "source_sha256": {}}
        for directory in ("api",):
            for file in sorted((ROOT / directory).rglob("*")):
                if file.suffix in (".py", ".sql", ".txt"):
                    self.data["source_sha256"][str(file.relative_to(ROOT))] = hashlib.sha256(file.read_bytes()).hexdigest()
        for name in ("scripts/verify_api.py", "scripts/verifier_safety.py", "scripts/verify_api.sh", "tests/api_acceptance.py"):
            self.data["source_sha256"][name] = hashlib.sha256((ROOT / name).read_bytes()).hexdigest()
        self.save()

    def now(self):
        return datetime.now().astimezone().isoformat()

    def sanitize(self, value):
        text = str(value).replace(str(ROOT), "<REPO>").replace(str(Path.home()), "<HOME>")
        for secret in self.passwords:
            text = text.replace(secret, "<redacted>")
        return re.sub(r'(https?://)[^\s/@]+:[^\s/@]+@', r'\1<redacted>@', text)

    def save(self):
        (self.folder / "results.json").write_text(self.sanitize(json.dumps(self.data, indent=2)) + "\n")

    def command(self, args, timeout=30, expected=0, private=False):
        started = self.now()
        try:
            proc = subprocess.run([str(arg) for arg in args], cwd=ROOT, capture_output=True, text=True, timeout=timeout)
            code, out, err = proc.returncode, proc.stdout, proc.stderr
        except subprocess.TimeoutExpired as exc:
            code = None
            out = (exc.stdout or b"")
            err = (exc.stderr or b"")
            out = out.decode(errors="replace") if isinstance(out, bytes) else out
            err = (err.decode(errors="replace") if isinstance(err, bytes) else err) + "\ncommand timed out"
        except OSError as exc:
            code, out, err = None, "", f"{type(exc).__name__}: {exc}"
        number = len(self.data["commands"]) + 1
        for suffix, content in (("stdout", out), ("stderr", err)):
            (self.folder / f"{number:04d}.{suffix}.txt").write_text("<private output omitted>\n" if private else self.sanitize(content))
        recorded = [str(arg) for arg in args]
        if private and recorded[:len(DOCKER) + 2] == DOCKER + ["network", "inspect"]:
            recorded = recorded[:len(DOCKER) + 2] + ["<private arguments omitted>"]
        self.data["commands"].append({"argv": recorded, "started": started, "ended": self.now(),
                                      "exit_code": code, "stdout": f"{number:04d}.stdout.txt", "stderr": f"{number:04d}.stderr.txt"})
        self.save()
        if expected is not None and code != expected:
            raise AssertionError(f"command {number}: expected {expected}, got {code}")
        return code, out, err

    def check(self, name, operation):
        started = self.now()
        try:
            operation()
        except Exception as exc:
            self.data["checks"].append({"name": name, "status": "FAILED_OR_BLOCKED", "started": started,
                                       "ended": self.now(), "reason": self.sanitize(f"{type(exc).__name__}: {exc}")})
            self.save()
            raise
        self.data["checks"].append({"name": name, "status": "PASSED", "started": started, "ended": self.now()})
        self.save()
        print(name + ": PASSED", flush=True)

    def dependencies(self):
        _, tracked, _ = self.command(["git", "ls-files", "--", "runs", ".local"])
        if any(line != "runs/README.md" for line in tracked.splitlines()):
            raise RuntimeError("raw/local paths already tracked; review before creating runtime data")
        self.command([sys.executable, "-m", "pip", "install", "-r", "api/requirements.txt"], timeout=600)
        self.command([sys.executable, "-m", "pip", "check"])
        self.command([sys.executable, "-m", "pip", "freeze"])
        self.data["dependencies"] = {name: importlib.metadata.version(name) for name in ("fastapi", "pydantic", "psycopg", "uvicorn")}
        self.save()

    def postgres(self, *, image_id=None):
        import psycopg
        from psycopg.conninfo import make_conninfo
        _, endpoint, _ = self.command(["docker", "context", "inspect", "desktop-linux", "--format", "{{.Endpoints.docker.Host}}"], private=True)
        if not endpoint.startswith("unix://"):
            raise RuntimeError("local Docker Unix endpoint required")
        tag = "postgres:16-bookworm"
        if image_id is not None and not re.fullmatch(r'sha256:[0-9a-f]{64}', image_id):
            raise ValueError('immutable cached database image ID required')
        for attempt in range(0 if image_id else 3):
            code, _, err = self.command(DOCKER + ["pull", "--platform", "linux/arm64", tag], timeout=600, expected=None)
            if code == 0:
                break
            if attempt == 2 or not (code == 1 and "failed to fetch oauth token" in err.lower() and err.rstrip().endswith(": EOF")):
                raise RuntimeError("PostgreSQL image pull failed; see command logs")
            time.sleep(2 * (attempt + 1))
        expected_image = image_id
        _, info, _ = self.command(DOCKER + ["image", "inspect", image_id or tag, "--format", '{{.Id}} {{.Os}}/{{.Architecture}} {{json .RepoDigests}}'])
        image_id, architecture, digests = info.strip().split(" ", 2)
        if expected_image and image_id != expected_image:
            raise RuntimeError('cached database image identity mismatch')
        if architecture != "linux/arm64" or not json.loads(digests):
            raise RuntimeError("unexpected database image identity")
        self.data["database_image"] = {"tag": tag, "id": image_id, "digests": json.loads(digests), "architecture": architecture}
        self.network = self.name + "-network"
        self.command(DOCKER + ["network", "create", "--label", "researchdock.run=" + self.name, self.network])
        self.volume = self.name + "-data"
        self.command(DOCKER + ["volume", "create", "--label", "researchdock.run=" + self.name, self.volume])
        fmt = '{{.Name}} {{index .Labels "researchdock.run"}}'
        _, ownership, _ = self.command(DOCKER + ["volume", "inspect", "--format", fmt, self.volume])
        if ownership.split() != [self.volume, self.name]:
            raise RuntimeError("database volume ownership mismatch")
        envfile = self.private / "postgres.env"
        with envfile.open("x") as handle:
            os.chmod(envfile, 0o600)
            handle.write("POSTGRES_DB=researchdock\nPOSTGRES_PASSWORD=" + self.passwords[0] + "\n")
        self.db_created = True  # Includes uncertain create/start outcomes in cleanup reconciliation.
        _, created, _ = self.command(DOCKER + ["run", "-d", "--name", self.name, "--label", "researchdock.run=" + self.name,
                               "--network", self.network,
                               "--platform", "linux/arm64", "--cpus", "1", "--memory", "512m",
                               "--publish", "127.0.0.1::5432", "--env-file", envfile,
                               "--mount", f"type=volume,src={self.volume},dst=/var/lib/postgresql/data", image_id])
        if not re.fullmatch("[0-9a-f]{64}", created.strip()):
            raise RuntimeError("database container ID missing")
        self.db_id = created.strip()
        _, running = owned_container(self.command, DOCKER, self.db_id, "researchdock.run", self.name)
        if not running:
            raise RuntimeError("database container not running")
        _, address, _ = self.command(DOCKER + ["port", self.db_id, "5432/tcp"])
        host, port = address.strip().rsplit(":", 1)
        if host != "127.0.0.1":
            raise RuntimeError("database port must be loopback-only")
        common = dict(host=host, port=port, dbname="researchdock", connect_timeout=2)
        self.admin_dsn = make_conninfo(**common, user="postgres", password=self.passwords[0])
        self.app_dsn = make_conninfo(**common, user="researchdock_app", password=self.passwords[1])
        deadline = time.monotonic() + 60
        while True:
            try:
                with psycopg.connect(self.admin_dsn) as conn:
                    self.data["postgres_version"] = conn.execute("SHOW server_version").fetchone()[0]
                break
            except psycopg.OperationalError:
                if time.monotonic() > deadline:
                    raise RuntimeError("project database readiness deadline exceeded")
                time.sleep(1)
        self.data["database"] = {"container": self.name, "volume": self.volume, "host": host, "port": int(port), "name": "researchdock"}
        self.save()

    def migration(self):
        import psycopg
        from psycopg import sql
        from api.migrate import migrate
        first = migrate(self.admin_dsn)
        assert first == sorted(file.name for file in (ROOT / 'api/migrations').glob('*.sql'))
        assert migrate(self.admin_dsn) == []
        with psycopg.connect(self.admin_dsn) as conn:
            conn.execute(sql.SQL("CREATE ROLE researchdock_app LOGIN PASSWORD {} NOSUPERUSER NOCREATEDB NOCREATEROLE").format(sql.Literal(self.passwords[1])))
            conn.execute("REVOKE ALL ON SCHEMA public FROM PUBLIC")
            conn.execute("REVOKE ALL ON DATABASE researchdock FROM PUBLIC")
            conn.execute("GRANT CONNECT ON DATABASE researchdock TO researchdock_app")
            conn.execute("INSERT INTO researchdock.principals(id) VALUES ('user-a'),('user-b')")
            conn.execute("GRANT USAGE ON SCHEMA researchdock TO researchdock_app")
            conn.execute("GRANT SELECT,INSERT ON researchdock.jobs TO researchdock_app")
            conn.execute("GRANT USAGE ON ALL SEQUENCES IN SCHEMA researchdock TO researchdock_app")
        with psycopg.connect(self.app_dsn) as conn:
            assert conn.execute("SELECT rolsuper,rolcreatedb,rolcreaterole FROM pg_roles WHERE rolname=current_user").fetchone() == (False, False, False)
        config = self.private / "api.json"
        with config.open("x") as handle:
            os.chmod(config, 0o600)
            json.dump({"database_url": self.app_dsn,
                       "dev_tokens": {self.passwords[2]: "user-a", self.passwords[3]: "user-b"}}, handle)
        self.data["migration"] = {"first_applied": first, "second_applied": [], "runtime_role": "researchdock_app", "superuser": False}
        self.save()

    def start_api(self):
        if self.listener is None:
            self.listener = socket.socket()
            self.listener.bind(("127.0.0.1", 0))
            self.listener.listen(128)
            self.url = f"http://127.0.0.1:{self.listener.getsockname()[1]}"
        environment = os.environ.copy()
        environment["PYTHONDONTWRITEBYTECODE"] = "1"
        environment["RESEARCHDOCK_DATABASE_URL"] = self.app_dsn
        environment["RESEARCHDOCK_DEV_TOKENS"] = json.dumps({self.passwords[2]: "user-a", self.passwords[3]: "user-b"})
        self.generation = getattr(self, "generation", 0) + 1
        self.api_log_path = self.private / f"api-{self.generation}.log"
        self.api_log = self.api_log_path.open("w")
        os.chmod(self.api_log_path, 0o600)
        args = [sys.executable, "-m", "uvicorn", "api.main:create_app", "--factory", "--fd", str(self.listener.fileno()), "--no-access-log"]
        self.api_process = subprocess.Popen(args, cwd=ROOT, env=environment, pass_fds=(self.listener.fileno(),), stdout=self.api_log, stderr=self.api_log)
        self.data.setdefault("api_processes", []).append({"argv": [str(arg) for arg in args], "pid": self.api_process.pid, "started": self.now()})
        self.save()
        from urllib.request import urlopen
        from urllib.error import HTTPError, URLError
        deadline = time.monotonic() + 20
        while time.monotonic() < deadline:
            if self.api_process.poll() is not None:
                raise RuntimeError("API startup failed; see API process log")
            try:
                urlopen(self.url + "/jobs/00000000-0000-0000-0000-000000000000", timeout=1)
            except HTTPError as exc:
                if exc.code == 401:
                    return
            except (URLError, TimeoutError):
                pass
            time.sleep(0.1)
        raise RuntimeError("API readiness deadline exceeded")

    def stop_api(self):
        if self.api_process is None:
            return
        process = self.api_process
        if process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=5)
        self.api_log.close()
        self.data["api_processes"][-1].update(ended=self.now(), exit_code=process.returncode, termination_confirmed=True)
        (self.folder / f"api-{self.generation}.log").write_text(self.sanitize(self.api_log_path.read_text()))
        self.api_process = None
        self.save()

    def cleanup(self):
        self.stop_api()
        if self.listener:
            self.listener.close()
        stopped = None
        if self.db_created:
            # A failed run command may have created a DB without returning its ID.
            reference = self.db_id
            if reference is None:
                _, present, _ = self.command(DOCKER + ["ps", "-a", "--no-trunc", "--filter",
                                                       "name=^/" + self.name + "$", "--format", "{{.ID}}"])
                if present.strip() and not re.fullmatch("[0-9a-f]{64}", present.strip()):
                    raise RuntimeError("ambiguous database container identity")
                reference = present.strip()
            if reference:
                stopped = stop_owned_container(self.command, DOCKER, reference, "researchdock.run",
                                               self.name, timeout=10)
        self.data["retained_resources"] = {"stopped_container": self.name if stopped else None,
                                           "stopped_container_id": stopped,
                                           "volume": getattr(self, "volume", None), "network": getattr(self, "network", None),
                                           "credentials": ".local/api-dev/" + self.name}

    def run(self):
        try:
            self.check("project dependency environment", self.dependencies)
            self.check("isolated real PostgreSQL", self.postgres)
            self.check("transactional migrations and restricted role", self.migration)
            # Import only after successful project dependency installation.
            import importlib.util
            spec = importlib.util.spec_from_file_location("api_acceptance", ROOT / "tests/api_acceptance.py")
            tests = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(tests)
            self.check("database constraints", lambda: tests.database_constraints(self))
            self.check("API process startup", self.start_api)
            self.check("submission, idempotency and owner permissions", lambda: tests.http_contract(self))
            self.check("concurrent submissions on PostgreSQL", lambda: tests.concurrent(self))
            self.check("API restart persistence", lambda: tests.restart(self))
        except BaseException as exc:
            self.data["failure"] = self.sanitize(f"{type(exc).__name__}: {exc}")
        finally:
            try:
                self.check("owned process stop and data retention", self.cleanup)
            except Exception:
                pass
            observed = {item["name"] for item in self.data["checks"]}
            for name in GATES:
                if name not in observed:
                    self.data["checks"].append({"name": name, "status": "NOT_RUN", "reason": "earlier prerequisite failed"})
            passed = "failure" not in self.data and len(self.data["checks"]) == len(GATES) and all(item["status"] == "PASSED" for item in self.data["checks"])
            self.data.update(status="PASSED" if passed else "FAILED_OR_BLOCKED", ended=self.now())
            self.save()
        print(f"{self.data['status']}: runs/{self.name}/results.json")
        return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(Run().run())
