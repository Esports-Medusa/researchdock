-- Preserve old migrations and runtime identity; authorize only audited lease handoff.
ALTER TABLE researchdock.service_runtimes
 ADD COLUMN image_id text,
 ADD COLUMN deployment_id text,
 ADD COLUMN container_id text,
 ADD COLUMN lease_epoch integer NOT NULL DEFAULT 0 CHECK(lease_epoch>=0),
 ADD COLUMN lease_session uuid;
CREATE TABLE researchdock.service_recoveries (
 id uuid PRIMARY KEY,
 runtime_id uuid NOT NULL REFERENCES researchdock.service_runtimes(id),
 from_epoch integer NOT NULL, to_epoch integer NOT NULL,
 session_id uuid NOT NULL, actor text NOT NULL,
 operation_id uuid NOT NULL REFERENCES researchdock.service_operations(id),
 service_generation integer NOT NULL, prior_lease_until timestamptz NOT NULL,
 evidence jsonb NOT NULL, at timestamptz NOT NULL DEFAULT clock_timestamp(),
 UNIQUE(runtime_id,from_epoch), UNIQUE(runtime_id,to_epoch), UNIQUE(runtime_id,session_id),
 CHECK(to_epoch=from_epoch+1), CHECK(prior_lease_until<=at)
);
CREATE OR REPLACE FUNCTION researchdock.guard_service_runtime() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF ROW(NEW.id,NEW.service_id,NEW.project_id,NEW.node_id,NEW.revision_id,NEW.generation,NEW.cpu,NEW.memory_mb,NEW.image_id,NEW.deployment_id)
    IS DISTINCT FROM ROW(OLD.id,OLD.service_id,OLD.project_id,OLD.node_id,OLD.revision_id,OLD.generation,OLD.cpu,OLD.memory_mb,OLD.image_id,OLD.deployment_id)
    OR (NOT OLD.held AND NEW IS DISTINCT FROM OLD) THEN
  RAISE EXCEPTION 'Service runtime identity/released record is immutable' USING ERRCODE='23514';
 END IF;
 IF NEW.container_id IS DISTINCT FROM OLD.container_id THEN
  IF OLD.container_id IS NOT NULL OR NEW.container_id IS NULL OR NOT EXISTS (
   SELECT 1 FROM researchdock.service_events WHERE runtime_id=OLD.id AND event='COMMAND_COMPLETED'
    AND evidence->>'action'='CREATE' AND evidence->>'outcome'='OK'
    AND evidence->'observation'->>'container_id'=NEW.container_id) THEN
   RAISE EXCEPTION 'container identity requires verified immutable creation proof' USING ERRCODE='23514';
  END IF;
 END IF;
 IF ROW(NEW.agent_id,NEW.lease_token,NEW.lease_epoch,NEW.lease_session)
    IS DISTINCT FROM ROW(OLD.agent_id,OLD.lease_token,OLD.lease_epoch,OLD.lease_session) THEN
  IF NOT OLD.held OR OLD.lease_until>clock_timestamp() OR NEW.lease_epoch<>OLD.lease_epoch+1
     OR NEW.lease_token=OLD.lease_token OR NEW.lease_session IS NULL OR NOT EXISTS (
      SELECT 1 FROM researchdock.service_recoveries WHERE runtime_id=OLD.id
       AND from_epoch=OLD.lease_epoch AND to_epoch=NEW.lease_epoch
       AND session_id=NEW.lease_session AND actor=NEW.agent_id
       AND prior_lease_until=OLD.lease_until) THEN
   RAISE EXCEPTION 'runtime lease handoff requires expired audited recovery' USING ERRCODE='23514';
  END IF;
 END IF;
 RETURN NEW;
END; $$;
