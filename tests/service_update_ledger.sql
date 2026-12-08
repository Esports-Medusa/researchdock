-- Test-only committed allocation curve; the same node lock orders transitions.
CREATE TABLE researchdock.service_update_curve (
 seq bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 at timestamptz NOT NULL DEFAULT clock_timestamp(), txid bigint NOT NULL,
 source text NOT NULL, object_id uuid NOT NULL,
 held_services integer NOT NULL, cpu integer NOT NULL, memory_mb integer NOT NULL
);
CREATE FUNCTION researchdock.capture_service_update_curve() RETURNS trigger
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,researchdock AS $$
DECLARE n integer; c integer; m integer;
BEGIN
 IF TG_OP='UPDATE' THEN
  IF TG_TABLE_NAME='service_runtimes' THEN
   IF NEW.held=OLD.held THEN RETURN NEW; END IF;
  ELSE
   IF NEW.state=OLD.state THEN RETURN NEW; END IF;
  END IF;
 END IF;
 PERFORM 1 FROM researchdock.nodes WHERE id='local' FOR UPDATE;
 SELECT count(*) INTO n FROM researchdock.service_runtimes WHERE held;
 SELECT COALESCE(sum(cpu),0),COALESCE(sum(memory_mb),0) INTO c,m FROM (
  SELECT cpu,memory_mb FROM researchdock.service_runtimes WHERE held
  UNION ALL SELECT cpu,memory_mb FROM researchdock.attempts WHERE state IN ('RUNNING','UNKNOWN')
 ) x;
 INSERT INTO researchdock.service_update_curve(txid,source,object_id,held_services,cpu,memory_mb)
 VALUES(txid_current(),TG_TABLE_NAME||':'||TG_OP,NEW.id,n,c,m);
 RETURN NEW;
END; $$;
CREATE TRIGGER update_curve_service AFTER INSERT OR UPDATE ON researchdock.service_runtimes
 FOR EACH ROW EXECUTE FUNCTION researchdock.capture_service_update_curve();
CREATE TRIGGER update_curve_job AFTER INSERT OR UPDATE ON researchdock.attempts
 FOR EACH ROW EXECUTE FUNCTION researchdock.capture_service_update_curve();
