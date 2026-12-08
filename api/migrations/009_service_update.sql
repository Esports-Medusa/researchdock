-- Stop-first fixed-version update; do not alter accepted migration checksums.
CREATE TABLE researchdock.service_revisions (
 id uuid PRIMARY KEY, service_id uuid NOT NULL REFERENCES researchdock.services(id),
 version text NOT NULL CHECK(version IN ('v1','v2')), image_id text,
 configuration jsonb NOT NULL, created_at timestamptz NOT NULL DEFAULT clock_timestamp()
);
-- Historical unclaimed v1 requests have no observed image identity to invent.
INSERT INTO researchdock.service_revisions(id,service_id,version,image_id,configuration)
 SELECT s.revision_id,s.id,'v1',
  (SELECT image_id FROM researchdock.service_runtimes r WHERE r.service_id=s.id
    ORDER BY r.held DESC,r.released_at DESC NULLS FIRST LIMIT 1),s.request->'configuration'
 FROM researchdock.services s;
CREATE FUNCTION researchdock.guard_service_revision() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 RAISE EXCEPTION 'Service revision history is immutable' USING ERRCODE='23514';
END; $$;
CREATE TRIGGER service_revision_history BEFORE UPDATE OR DELETE ON researchdock.service_revisions
 FOR EACH ROW EXECUTE FUNCTION researchdock.guard_service_revision();
ALTER TABLE researchdock.services ADD FOREIGN KEY(revision_id)
 REFERENCES researchdock.service_revisions(id) DEFERRABLE INITIALLY DEFERRED;
ALTER TABLE researchdock.service_operations DROP CONSTRAINT service_operations_kind_check;
ALTER TABLE researchdock.service_operations ADD CHECK(kind IN ('DEPLOY','UPDATE','STOP','DELETE'));
ALTER TABLE researchdock.service_operations ADD COLUMN phase text
 CHECK(phase IN ('CLEANING_OLD','WAITING_CAPACITY','STARTING_NEW','COMPLETE'));
ALTER TABLE researchdock.service_operations ADD COLUMN source_revision uuid
 REFERENCES researchdock.service_revisions(id);
ALTER TABLE researchdock.service_operations ADD COLUMN launch_claimed_at timestamptz;
CREATE OR REPLACE FUNCTION researchdock.guard_service_identity() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF ROW(NEW.id,NEW.user_id,NEW.project_id,NEW.target,NEW.request,NEW.created_at)
    IS DISTINCT FROM ROW(OLD.id,OLD.user_id,OLD.project_id,OLD.target,OLD.request,OLD.created_at) THEN
  RAISE EXCEPTION 'Service identity is immutable' USING ERRCODE='23514';
 END IF;
 IF NEW.generation < OLD.generation OR NEW.generation > OLD.generation+1 THEN
  RAISE EXCEPTION 'invalid desired generation' USING ERRCODE='23514';
 END IF;
 IF NEW.revision_id IS DISTINCT FROM OLD.revision_id AND
   (NEW.generation<>OLD.generation+1 OR NOT EXISTS (
    SELECT 1 FROM researchdock.service_operations o JOIN researchdock.service_revisions v
     ON v.id=o.revision_id WHERE o.id=NEW.current_operation AND o.service_id=OLD.id
      AND o.kind='UPDATE' AND o.state='PENDING' AND o.phase='CLEANING_OLD'
      AND o.source_revision=OLD.revision_id AND o.revision_id=NEW.revision_id
      AND o.generation=NEW.generation AND v.service_id=OLD.id)) THEN
  RAISE EXCEPTION 'revision change requires accepted immutable update' USING ERRCODE='23514';
 END IF;
 RETURN NEW;
END; $$;
