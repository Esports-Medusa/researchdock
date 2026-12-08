-- Add cancellation without modifying either previously accepted migration.
ALTER TABLE researchdock.jobs DROP CONSTRAINT jobs_status_check;
ALTER TABLE researchdock.jobs ADD CONSTRAINT jobs_status_check CHECK
 (status IN ('QUEUED','RUNNING','SUCCEEDED','FAILED','TIMED_OUT','UNKNOWN','CANCEL_REQUESTED','CANCELLED'));
DO $$ DECLARE constraint_name text;
BEGIN
 FOR constraint_name IN SELECT conname FROM pg_constraint
  WHERE conrelid='researchdock.jobs'::regclass AND contype='c'
    AND pg_get_constraintdef(oid) LIKE '%current_attempt%'
 LOOP EXECUTE format('ALTER TABLE researchdock.jobs DROP CONSTRAINT %I', constraint_name); END LOOP;
END; $$;
ALTER TABLE researchdock.jobs ADD CONSTRAINT jobs_attempt_presence CHECK
 ((status='QUEUED' AND current_attempt IS NULL) OR status='CANCELLED'
  OR (status NOT IN ('QUEUED','CANCELLED') AND current_attempt IS NOT NULL));
ALTER TABLE researchdock.attempts DROP CONSTRAINT attempts_state_check;
ALTER TABLE researchdock.attempts ADD CONSTRAINT attempts_state_check CHECK
 (state IN ('RUNNING','SUCCEEDED','FAILED','TIMED_OUT','UNKNOWN','CANCELLED'));
-- CANCEL_REQUESTED is a job state; its RUNNING attempt retains its reservation.
CREATE OR REPLACE FUNCTION researchdock.guard_job_transition() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF NEW.request IS DISTINCT FROM OLD.request OR NEW.user_id IS DISTINCT FROM OLD.user_id
    OR NEW.idempotency_key IS DISTINCT FROM OLD.idempotency_key THEN
  RAISE EXCEPTION 'job identity and request are immutable' USING ERRCODE='23514';
 END IF;
 IF NOT ((OLD.status='QUEUED' AND NEW.status IN ('RUNNING','CANCELLED'))
      OR (OLD.status='RUNNING' AND NEW.status IN ('RUNNING','SUCCEEDED','FAILED','TIMED_OUT','UNKNOWN','CANCEL_REQUESTED'))
      OR (OLD.status='CANCEL_REQUESTED' AND NEW.status IN ('CANCELLED','UNKNOWN'))) THEN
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
