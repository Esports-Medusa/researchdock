-- One owner-requested retry. Terminal attempts and their audit remain immutable.
ALTER TABLE researchdock.attempts DROP CONSTRAINT attempts_job_id_key;
ALTER TABLE researchdock.attempts ADD COLUMN attempt_no integer NOT NULL DEFAULT 1
 CHECK (attempt_no BETWEEN 1 AND 2);
ALTER TABLE researchdock.attempts ADD UNIQUE(job_id,attempt_no);
CREATE UNIQUE INDEX one_unresolved_attempt_per_job ON researchdock.attempts(job_id)
 WHERE state IN ('RUNNING','UNKNOWN');
CREATE UNIQUE INDEX one_retry_request_per_attempt ON researchdock.attempt_events(attempt_id)
 WHERE event='RETRY_REQUESTED';
ALTER TABLE researchdock.attempt_events ADD CONSTRAINT retry_audit_evidence CHECK (
 event <> 'RETRY_REQUESTED' OR (attempt_id IS NOT NULL AND actor IS NOT NULL
  AND evidence IS NOT NULL AND from_state IS NOT NULL AND from_state='FAILED'
  AND to_state IS NOT NULL AND to_state='QUEUED'));
ALTER TABLE researchdock.jobs DROP CONSTRAINT jobs_attempt_presence;
ALTER TABLE researchdock.jobs ADD CONSTRAINT jobs_attempt_presence CHECK (
 status IN ('QUEUED','CANCELLED') OR current_attempt IS NOT NULL);

CREATE FUNCTION researchdock.retry_authorized(job uuid, previous uuid) RETURNS boolean
 LANGUAGE sql STABLE AS $$
 SELECT EXISTS (
  SELECT 1 FROM researchdock.attempts a JOIN researchdock.attempt_events e ON e.attempt_id=a.id
  JOIN researchdock.jobs j ON j.id=a.job_id
  WHERE a.id=previous AND a.job_id=job AND a.attempt_no=1 AND a.state='FAILED'
   AND a.finished_at IS NOT NULL AND e.event='RETRY_REQUESTED' AND e.actor=j.user_id
   AND e.evidence->>'policy'='statistics-output-permission-v1'
   AND e.evidence->'source_result'->>'termination_confirmed'='true'
   AND e.evidence->'source_result'->>'exit_code'='75'
   AND e.evidence->'source_result'->'retry'->>'policy'='statistics-output-permission-v1'
   AND NOT (e.evidence->'source_result' ? 'reconciliation_event_id')
   AND j.request->>'template'='statistics' AND j.request->>'version'='v1'
   AND j.request->>'environment'='local'
 )
$$;

CREATE OR REPLACE FUNCTION researchdock.guard_job_transition() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF NEW.request IS DISTINCT FROM OLD.request OR NEW.user_id IS DISTINCT FROM OLD.user_id
    OR NEW.idempotency_key IS DISTINCT FROM OLD.idempotency_key THEN
  RAISE EXCEPTION 'job identity and request are immutable' USING ERRCODE='23514';
 END IF;
 IF NOT ((OLD.status='QUEUED' AND NEW.status IN ('RUNNING','CANCELLED'))
      OR (OLD.status='RUNNING' AND NEW.status IN ('RUNNING','SUCCEEDED','FAILED','TIMED_OUT','UNKNOWN','CANCEL_REQUESTED'))
      OR (OLD.status='CANCEL_REQUESTED' AND NEW.status IN ('CANCELLED','UNKNOWN'))
      OR (OLD.status='UNKNOWN' AND NEW.status IN ('SUCCEEDED','FAILED','TIMED_OUT','CANCELLED')
          AND EXISTS (SELECT 1 FROM researchdock.attempt_events e
                      WHERE e.attempt_id=OLD.current_attempt AND e.event='RECONCILED'
                        AND e.from_state='UNKNOWN' AND e.to_state=NEW.status))
      OR (OLD.status='FAILED' AND NEW.status='QUEUED'
          AND researchdock.retry_authorized(OLD.id,OLD.current_attempt)
          AND COALESCE(OLD.result->'retry'->>'policy'='statistics-output-permission-v1',false)
          AND NOT EXISTS (SELECT 1 FROM researchdock.attempts WHERE job_id=OLD.id AND attempt_no=2))) THEN
  RAISE EXCEPTION 'invalid or terminal transition' USING ERRCODE='23514';
 END IF;
 IF OLD.status <> 'QUEUED' AND NEW.current_attempt IS DISTINCT FROM OLD.current_attempt THEN
  RAISE EXCEPTION 'attempt cannot be replaced outside claim' USING ERRCODE='23514';
 END IF;
 IF OLD.status='FAILED' AND NEW.status='QUEUED' AND NEW.result IS NOT NULL THEN
  RAISE EXCEPTION 'requeued job cannot publish an old result' USING ERRCODE='23514';
 END IF;
 IF OLD.status='QUEUED' AND NEW.status='CANCELLED'
    AND NEW.current_attempt IS DISTINCT FROM OLD.current_attempt THEN
  RAISE EXCEPTION 'queued cancellation cannot create an attempt' USING ERRCODE='23514';
 END IF;
 IF OLD.status='QUEUED' AND NEW.status='RUNNING' AND NOT EXISTS (
   SELECT 1 FROM researchdock.attempts a WHERE a.id=NEW.current_attempt AND a.job_id=NEW.id
    AND a.state='RUNNING' AND ((OLD.current_attempt IS NULL AND a.attempt_no=1)
      OR (OLD.current_attempt IS NOT NULL AND a.attempt_no=2
          AND researchdock.retry_authorized(OLD.id,OLD.current_attempt)))) THEN
  RAISE EXCEPTION 'claim must install the authorized new attempt' USING ERRCODE='23514';
 END IF;
 RETURN NEW;
END; $$;

CREATE FUNCTION researchdock.guard_attempt_insert() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE current_id uuid; job_status text;
BEGIN
 SELECT status,current_attempt INTO job_status,current_id FROM researchdock.jobs WHERE id=NEW.job_id;
 IF job_status IS DISTINCT FROM 'QUEUED' OR NEW.state <> 'RUNNING'
    OR NOT ((NEW.attempt_no=1 AND current_id IS NULL)
         OR (NEW.attempt_no=2 AND researchdock.retry_authorized(NEW.job_id,current_id))) THEN
  RAISE EXCEPTION 'attempt requires authorized queued claim' USING ERRCODE='23514';
 END IF;
 RETURN NEW;
END; $$;
CREATE TRIGGER attempt_insert BEFORE INSERT ON researchdock.attempts
 FOR EACH ROW EXECUTE FUNCTION researchdock.guard_attempt_insert();
CREATE FUNCTION researchdock.guard_initial_job() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF NEW.status <> 'QUEUED' OR NEW.current_attempt IS NOT NULL OR NEW.result IS NOT NULL THEN
  RAISE EXCEPTION 'new job must be unclaimed QUEUED' USING ERRCODE='23514';
 END IF;
 RETURN NEW;
END; $$;
CREATE TRIGGER initial_job BEFORE INSERT ON researchdock.jobs
 FOR EACH ROW EXECUTE FUNCTION researchdock.guard_initial_job();

-- Keep the original immutable-attempt guard, including terminal result protection.
CREATE FUNCTION researchdock.guard_attempt_number() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF NEW.attempt_no IS DISTINCT FROM OLD.attempt_no THEN
  RAISE EXCEPTION 'attempt number is immutable' USING ERRCODE='23514';
 END IF;
 RETURN NEW;
END; $$;
CREATE TRIGGER attempt_number BEFORE UPDATE ON researchdock.attempts
 FOR EACH ROW EXECUTE FUNCTION researchdock.guard_attempt_number();
