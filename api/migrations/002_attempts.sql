ALTER TABLE researchdock.jobs DROP CONSTRAINT jobs_status_check;
ALTER TABLE researchdock.jobs ADD COLUMN result jsonb;
ALTER TABLE researchdock.jobs ADD CONSTRAINT jobs_status_check CHECK
 (status IN ('QUEUED','RUNNING','SUCCEEDED','FAILED','TIMED_OUT','UNKNOWN'));
ALTER TABLE researchdock.jobs ADD CHECK (status <> 'SUCCEEDED' OR result IS NOT NULL);
CREATE TABLE researchdock.nodes (
 id text PRIMARY KEY, cpu integer NOT NULL CHECK(cpu > 0),
 memory_mb integer NOT NULL CHECK(memory_mb > 0),
 user_limit integer NOT NULL CHECK(user_limit > 0),
 heartbeat_at timestamptz NOT NULL DEFAULT clock_timestamp()
);
CREATE TABLE researchdock.attempts (
 id uuid PRIMARY KEY, job_id uuid UNIQUE NOT NULL REFERENCES researchdock.jobs(id),
 node_id text NOT NULL REFERENCES researchdock.nodes(id),
 worker_id text NOT NULL, token uuid NOT NULL,
 lease_until timestamptz NOT NULL,
 state text NOT NULL CHECK(state IN ('RUNNING','SUCCEEDED','FAILED','TIMED_OUT','UNKNOWN')),
 cpu integer NOT NULL CHECK(cpu > 0), memory_mb integer NOT NULL CHECK(memory_mb > 0),
 started_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 finished_at timestamptz,
 CHECK ((finished_at IS NULL) = (state IN ('RUNNING','UNKNOWN')))
);
-- No automatic retry: UNIQUE(job_id) must evolve only with reconciliation.
CREATE TABLE researchdock.attempt_events (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 attempt_id uuid, event text NOT NULL, at timestamptz NOT NULL DEFAULT clock_timestamp()
);
ALTER TABLE researchdock.jobs ADD COLUMN current_attempt uuid REFERENCES researchdock.attempts(id);
ALTER TABLE researchdock.jobs ADD CHECK ((status = 'QUEUED') = (current_attempt IS NULL));
CREATE FUNCTION researchdock.guard_job_transition() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF NEW.request IS DISTINCT FROM OLD.request OR NEW.user_id IS DISTINCT FROM OLD.user_id
    OR NEW.idempotency_key IS DISTINCT FROM OLD.idempotency_key THEN
   RAISE EXCEPTION 'job identity and request are immutable' USING ERRCODE = '23514';
 END IF;
 IF OLD.status <> 'RUNNING' AND NOT (OLD.status = 'QUEUED' AND NEW.status = 'RUNNING') THEN
   RAISE EXCEPTION 'terminal or unresolved job is immutable' USING ERRCODE = '23514';
 END IF;
 IF OLD.status = 'RUNNING' AND (NEW.status = 'QUEUED' OR NEW.current_attempt IS DISTINCT FROM OLD.current_attempt) THEN
   RAISE EXCEPTION 'attempt cannot be replaced' USING ERRCODE = '23514';
 END IF;
 RETURN NEW;
END; $$;
CREATE TRIGGER job_transition BEFORE UPDATE ON researchdock.jobs
 FOR EACH ROW EXECUTE FUNCTION researchdock.guard_job_transition();
