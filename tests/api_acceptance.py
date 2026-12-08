"""Real HTTP/PostgreSQL checks invoked only by the isolated API runner."""
from concurrent.futures import ThreadPoolExecutor
import copy
import json
from threading import Barrier
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from uuid import UUID, uuid4

import psycopg
from psycopg.types.json import Jsonb

BODY = {"template": "statistics", "version": "v1", "dataset_id": "synthetic-v1",
        "parameters": {}, "environment": "local", "cpu": 1, "memory_mb": 256, "time_limit_s": 60}


def request(run, method, path, body=None, key=None, user="a", expected=None, extra_headers=None):
    headers = {"Content-Type": "application/json"}
    if user in ("a", "b"):
        headers["Authorization"] = "Bearer " + run.passwords[2 if user == "a" else 3]
    elif user == "invalid":
        headers["Authorization"] = "Bearer invalid"
    if key is not None:
        headers["Idempotency-Key"] = key
    headers.update(extra_headers or {})
    req = Request(run.url + path, data=None if body is None else json.dumps(body).encode(), headers=headers, method=method)
    try:
        with urlopen(req, timeout=15) as response:
            code, value = response.status, json.load(response)
    except HTTPError as error:
        code, value = error.code, json.load(error)
    # No headers/tokens or environment values enter evidence.
    run.data.setdefault("http_checks", []).append({"method": method, "path": path, "principal": user,
                                                  "key": key, "body": body, "expected": expected,
                                                  "status": code, "response": value})
    if expected is not None:
        assert code == expected, f"{method} {path}: expected {expected}, got {code}"
    return code, value


def database_constraints(run):
    from api.migrate import migrate
    insert = "INSERT INTO researchdock.jobs(id,user_id,idempotency_key,request) VALUES (%s,%s,%s,%s)"
    outcomes = []
    with psycopg.connect(run.app_dsn, autocommit=True) as conn:
        def reject(label, statement, params, expected_type):
            try:
                with conn.transaction():
                    conn.execute(statement, params)
            except expected_type as exc:
                outcomes.append({"case": label, "sqlstate": exc.sqlstate, "rejected": True})
            else:
                raise AssertionError(label + " was accepted")

        seed_id = uuid4()
        conn.execute(insert, (seed_id, "user-a", "constraint-original", Jsonb(BODY)))
        reject("duplicate-user-key", insert, (uuid4(), "user-a", "constraint-original", Jsonb(BODY)), psycopg.errors.UniqueViolation)
        reject("unknown-principal", insert, (uuid4(), "unknown", "constraint-owner", Jsonb(BODY)), psycopg.errors.ForeignKeyViolation)
        for field, value in (("cpu", 0), ("memory_mb", 2048), ("parameters", {"bad": 1}), ("dataset_id", "private"), ("user_id", "user-b")):
            reject("request-" + field, insert, (uuid4(), "user-a", "constraint-" + field, Jsonb(dict(BODY, **{field: value}))), psycopg.errors.CheckViolation)
        reject("blank-key", insert, (uuid4(), "user-a", " ", Jsonb(BODY)), psycopg.errors.CheckViolation)
        reject("false-status", "INSERT INTO researchdock.jobs(id,user_id,idempotency_key,request,status) VALUES (%s,%s,%s,%s,'SUCCEEDED')",
               (uuid4(), "user-a", "constraint-status", Jsonb(BODY)), psycopg.errors.CheckViolation)
        reject("runtime-update-denied", "UPDATE researchdock.jobs SET status='QUEUED' WHERE id=%s", (seed_id,), psycopg.errors.InsufficientPrivilege)
        assert conn.execute("SELECT status FROM researchdock.jobs WHERE id=%s", (seed_id,)).fetchone() == ("QUEUED",)
        assert conn.execute("SELECT count(*) FROM researchdock.jobs WHERE idempotency_key LIKE 'constraint-%'").fetchone()[0] == 1
    with psycopg.connect(run.admin_dsn, autocommit=True) as admin:
        original = admin.execute("SELECT sha256 FROM researchdock.schema_migrations WHERE name='001_jobs.sql'").fetchone()[0]
        try:
            admin.execute("UPDATE researchdock.schema_migrations SET sha256='synthetic-corruption' WHERE name='001_jobs.sql'")
            try:
                migrate(run.admin_dsn)
            except ValueError:
                outcomes.append({"case": "migration-checksum-drift", "rejected": True})
            else:
                raise AssertionError("migration drift accepted")
        finally:
            admin.execute("UPDATE researchdock.schema_migrations SET sha256=%s WHERE name='001_jobs.sql'", (original,))
        assert migrate(run.admin_dsn) == []
    run.data["database_constraint_checks"] = outcomes
    run.save()


def http_contract(run):
    request(run, "POST", "/jobs", BODY, "unauth", user=None, expected=401)
    request(run, "POST", "/jobs", BODY, "invalid-token", user="invalid", expected=401)
    request(run, "POST", "/jobs", BODY, "spoof-header", user=None, expected=401, extra_headers={"X-User-Id": "user-a"})
    _, created = request(run, "POST", "/jobs", BODY, "first", expected=201)
    assert set(created) == {"id", "status", "request"} and created["status"] == "QUEUED" and created["request"] == BODY
    UUID(created["id"])
    run.persisted = created
    _, repeat = request(run, "POST", "/jobs", dict(reversed(list(BODY.items()))), "first", expected=200)
    assert repeat == created
    for field, value in (("cpu", 2), ("memory_mb", 512), ("time_limit_s", 61), ("environment", "cloud")):
        request(run, "POST", "/jobs", dict(BODY, **{field: value}), "first", expected=409)
    _, own = request(run, "GET", "/jobs/" + created["id"], expected=200)
    assert own == created
    request(run, "GET", "/jobs/" + created["id"], user="b", expected=404)
    request(run, "GET", "/jobs/" + created["id"], user=None, expected=401)
    request(run, "GET", "/jobs/" + str(uuid4()), expected=404)
    request(run, "GET", "/jobs/not-a-uuid", expected=422)
    _, other = request(run, "POST", "/jobs", dict(BODY, cpu=2), "first", user="b", expected=201)
    assert other["id"] != created["id"] and other["request"]["cpu"] == 2
    request(run, "GET", "/jobs/" + other["id"], user="a", expected=404)
    _, other_own = request(run, "GET", "/jobs/" + other["id"], user="b", expected=200)
    assert other_own == other
    for field in BODY:
        invalid = copy.deepcopy(BODY)
        del invalid[field]
        request(run, "POST", "/jobs", invalid, "invalid", expected=422)
    invalid_values = {"template": ["shell"], "version": ["v2"], "dataset_id": ["private"],
                      "parameters": [{"x": 1}, []], "environment": ["other"], "user_id": ["user-b"],
                      "cpu": [True, "1", 1.0, 0, 3], "memory_mb": [False, "256", 127, 1025],
                      "time_limit_s": [True, "60", 0, 301]}
    for field, values in invalid_values.items():
        for value in values:
            request(run, "POST", "/jobs", dict(BODY, **{field: value}), "invalid", expected=422)
    for key in (None, "", " ", "x" * 129, "contains\ttab"):
        request(run, "POST", "/jobs", BODY, key, expected=422)
    request(run, "POST", "/jobs", dict(BODY, cpu=2, memory_mb=1024, time_limit_s=300, environment="cloud"), "valid-max", expected=201)
    request(run, "POST", "/jobs", dict(BODY, memory_mb=128, time_limit_s=1), "valid-min", expected=201)
    request(run, "POST", "/jobs", BODY, "after-errors", expected=201)
    with psycopg.connect(run.app_dsn) as conn:
        assert conn.execute("SELECT count(*) FROM researchdock.jobs WHERE idempotency_key='invalid'").fetchone()[0] == 0
        assert conn.execute("SELECT DISTINCT status FROM researchdock.jobs").fetchall() == [("QUEUED",)]
    run.save()


def concurrent(run):
    def collide(key, bodies):
        barrier = Barrier(len(bodies))
        def submit(body):
            barrier.wait(timeout=10)
            return request(run, "POST", "/jobs", body, key)
        with ThreadPoolExecutor(max_workers=len(bodies)) as pool:
            replies = list(pool.map(submit, bodies))
        with psycopg.connect(run.app_dsn) as conn:
            assert conn.execute("SELECT count(*) FROM researchdock.jobs WHERE user_id='user-a' AND idempotency_key=%s", (key,)).fetchone()[0] == 1
        return replies
    same = collide("race-same", [BODY] * 4)
    assert sorted(code for code, _ in same) == [200, 200, 200, 201]
    assert len({body["id"] for _, body in same}) == 1
    different = collide("race-different", [BODY, dict(BODY, cpu=2)])
    assert sorted(code for code, _ in different) == [201, 409]
    request(run, "POST", "/jobs", BODY, "post-race-recovery", expected=201)
    run.save()


def restart(run):
    previous_pid = run.api_process.pid
    saved = run.persisted
    run.stop_api()
    run.start_api()
    assert run.api_process.pid != previous_pid
    _, fetched = request(run, "GET", "/jobs/" + saved["id"], expected=200)
    assert fetched == saved
    _, repeated = request(run, "POST", "/jobs", BODY, "first", expected=200)
    assert repeated == saved
    request(run, "GET", "/jobs/" + saved["id"], user="b", expected=404)
    with psycopg.connect(run.app_dsn) as conn:
        assert conn.execute("SELECT status,request FROM researchdock.jobs WHERE id=%s", (saved["id"],)).fetchone() == ("QUEUED", BODY)
    run.data["restart_persistence"] = {"old_pid": previous_pid, "new_pid": run.api_process.pid,
                                       "same_job_id": saved["id"], "same_request": True, "status": "QUEUED"}
    run.save()
