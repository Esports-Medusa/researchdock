-- Additive guards: no accepted Job migration is edited.
CREATE FUNCTION researchdock.guard_service_identity() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF ROW(NEW.id,NEW.user_id,NEW.project_id,NEW.target,NEW.request,NEW.revision_id,NEW.created_at)
    IS DISTINCT FROM ROW(OLD.id,OLD.user_id,OLD.project_id,OLD.target,OLD.request,OLD.revision_id,OLD.created_at) THEN
  RAISE EXCEPTION 'Service v1 identity/revision is immutable' USING ERRCODE='23514';
 END IF;
 IF NEW.generation < OLD.generation OR NEW.generation > OLD.generation+1 THEN
  RAISE EXCEPTION 'invalid desired generation' USING ERRCODE='23514';
 END IF;
 RETURN NEW;
END; $$;
CREATE TRIGGER service_identity BEFORE UPDATE ON researchdock.services
 FOR EACH ROW EXECUTE FUNCTION researchdock.guard_service_identity();
CREATE FUNCTION researchdock.guard_service_runtime() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF ROW(NEW.id,NEW.service_id,NEW.project_id,NEW.node_id,NEW.revision_id,NEW.generation,NEW.cpu,NEW.memory_mb,NEW.agent_id,NEW.lease_token)
    IS DISTINCT FROM ROW(OLD.id,OLD.service_id,OLD.project_id,OLD.node_id,OLD.revision_id,OLD.generation,OLD.cpu,OLD.memory_mb,OLD.agent_id,OLD.lease_token)
    OR (NOT OLD.held AND NEW IS DISTINCT FROM OLD) THEN
  RAISE EXCEPTION 'Service runtime identity/released record is immutable' USING ERRCODE='23514';
 END IF;
 RETURN NEW;
END; $$;
CREATE TRIGGER service_runtime_identity BEFORE UPDATE ON researchdock.service_runtimes
 FOR EACH ROW EXECUTE FUNCTION researchdock.guard_service_runtime();
