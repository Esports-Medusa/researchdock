-- Explicit rollback selects a saved previous stable revision; no new revision.
ALTER TABLE researchdock.service_operations DROP CONSTRAINT service_operations_kind_check;
ALTER TABLE researchdock.service_operations ADD CHECK(kind IN ('DEPLOY','UPDATE','ROLLBACK','STOP','DELETE'));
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
      AND o.kind IN ('UPDATE','ROLLBACK') AND o.state='PENDING' AND o.phase='CLEANING_OLD'
      AND o.source_revision=OLD.revision_id AND o.revision_id=NEW.revision_id
      AND o.generation=NEW.generation AND v.service_id=OLD.id
      AND (o.kind='UPDATE' OR (OLD.previous_stable_revision IS NOT NULL
       AND o.revision_id=OLD.previous_stable_revision)))) THEN
  RAISE EXCEPTION 'revision change requires accepted update or frozen previous-stable rollback' USING ERRCODE='23514';
 END IF;
 RETURN NEW;
END; $$;
