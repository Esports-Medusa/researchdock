-- An explicit, uniquely audited resolution is the only UNKNOWN exit path.
ALTER TABLE researchdock.attempt_events
 ADD COLUMN actor text REFERENCES researchdock.principals(id),
 ADD COLUMN evidence jsonb,
 ADD COLUMN from_state text,
 ADD COLUMN to_state text;
ALTER TABLE researchdock.attempt_events ADD CONSTRAINT reconciliation_evidence CHECK (
 event <> 'RECONCILED' OR
 (attempt_id IS NOT NULL AND actor IS NOT NULL AND evidence IS NOT NULL
  AND from_state IS NOT NULL AND to_state IS NOT NULL
  AND from_state='UNKNOWN' AND to_state IN ('SUCCEEDED','FAILED','TIMED_OUT','CANCELLED')));
CREATE UNIQUE INDEX one_reconciliation_per_attempt
 ON researchdock.attempt_events(attempt_id) WHERE event='RECONCILED';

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
                        AND e.from_state='UNKNOWN' AND e.to_state=NEW.status))) THEN
  RAISE EXCEPTION 'invalid or terminal transition' USING ERRCODE='23514';
 END IF;
 IF OLD.status <> 'QUEUED' AND NEW.current_attempt IS DISTINCT FROM OLD.current_attempt THEN
  RAISE EXCEPTION 'attempt cannot be replaced' USING ERRCODE='23514';
 END IF;
 IF OLD.status='QUEUED' AND NEW.status='CANCELLED' AND NEW.current_attempt IS NOT NULL THEN
  RAISE EXCEPTION 'queued cancellation cannot create an attempt' USING ERRCODE='23514';
 END IF;
 RETURN NEW;
END; $$;

CREATE FUNCTION researchdock.guard_attempt_transition() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF ROW(NEW.id,NEW.job_id,NEW.node_id,NEW.worker_id,NEW.token,NEW.cpu,NEW.memory_mb,NEW.started_at)
    IS DISTINCT FROM ROW(OLD.id,OLD.job_id,OLD.node_id,OLD.worker_id,OLD.token,OLD.cpu,OLD.memory_mb,OLD.started_at) THEN
  RAISE EXCEPTION 'attempt identity and reservation are immutable' USING ERRCODE='23514';
 END IF;
 IF OLD.state NOT IN ('RUNNING','UNKNOWN') THEN
  RAISE EXCEPTION 'terminal attempt is immutable' USING ERRCODE='23514';
 END IF;
 IF OLD.state='UNKNOWN' AND NOT (
    NEW.state IN ('SUCCEEDED','FAILED','TIMED_OUT','CANCELLED') AND EXISTS (
     SELECT 1 FROM researchdock.attempt_events e WHERE e.attempt_id=OLD.id
      AND e.event='RECONCILED' AND e.from_state='UNKNOWN' AND e.to_state=NEW.state)) THEN
  RAISE EXCEPTION 'UNKNOWN requires audited reconciliation' USING ERRCODE='23514';
 END IF;
 RETURN NEW;
END; $$;
CREATE TRIGGER attempt_transition BEFORE UPDATE ON researchdock.attempts
 FOR EACH ROW EXECUTE FUNCTION researchdock.guard_attempt_transition();

CREATE FUNCTION researchdock.guard_attempt_event() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 RAISE EXCEPTION 'attempt audit is append only' USING ERRCODE='23514';
END; $$;
CREATE TRIGGER attempt_event_immutable BEFORE UPDATE OR DELETE ON researchdock.attempt_events
 FOR EACH ROW EXECUTE FUNCTION researchdock.guard_attempt_event();
