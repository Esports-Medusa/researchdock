-- Test-only instrumentation, installed in each new isolated verification DB.
-- Node lock precedes sequence allocation: resource-changing transactions serialize.
CREATE TABLE researchdock.load_events (
 seq bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 at timestamptz NOT NULL DEFAULT clock_timestamp(), txid bigint NOT NULL,
 event text NOT NULL, job_id uuid NOT NULL, attempt_id uuid,
 old_state text, new_state text NOT NULL,
 charged integer NOT NULL, cpu integer NOT NULL, memory_mb integer NOT NULL,
 queued integer NOT NULL, running_jobs integer NOT NULL, holdings jsonb NOT NULL
);
CREATE FUNCTION researchdock.capture_load_event() RETURNS trigger
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,researchdock AS $$
DECLARE j uuid; a uuid; previous text; following text;
 n integer; c integer; m integer; q integer; r integer; held jsonb;
BEGIN
 IF TG_TABLE_NAME='attempts' THEN
  IF TG_OP='UPDATE' AND NEW.state IS NOT DISTINCT FROM OLD.state THEN RETURN NEW; END IF;
  j:=NEW.job_id; a:=NEW.id; following:=NEW.state;
  IF TG_OP='UPDATE' THEN previous:=OLD.state; END IF;
 ELSE
  IF TG_OP='UPDATE' AND NEW.status IS NOT DISTINCT FROM OLD.status
     AND NEW.current_attempt IS NOT DISTINCT FROM OLD.current_attempt THEN RETURN NEW; END IF;
  j:=NEW.id; a:=NEW.current_attempt; following:=NEW.status;
  IF TG_OP='UPDATE' THEN previous:=OLD.status; END IF;
 END IF;
 PERFORM 1 FROM researchdock.nodes WHERE id='local' FOR UPDATE;
 SELECT count(*),COALESCE(sum(x.cpu),0),COALESCE(sum(x.memory_mb),0),
        COALESCE(jsonb_agg(jsonb_build_object('id',x.id,'job_id',x.job_id,'state',x.state,
         'cpu',x.cpu,'memory_mb',x.memory_mb,'owner',y.user_id) ORDER BY x.id),'[]'::jsonb)
  INTO n,c,m,held FROM researchdock.attempts x JOIN researchdock.jobs y ON y.id=x.job_id
  WHERE x.node_id='local' AND x.state IN ('RUNNING','UNKNOWN');
 SELECT count(*) FILTER(WHERE status='QUEUED'),count(*) FILTER(WHERE status IN ('RUNNING','CANCEL_REQUESTED'))
  INTO q,r FROM researchdock.jobs;
 INSERT INTO researchdock.load_events(txid,event,job_id,attempt_id,old_state,new_state,
                                     charged,cpu,memory_mb,queued,running_jobs,holdings)
 VALUES(txid_current(),TG_TABLE_NAME||':'||TG_OP,j,a,previous,following,n,c,m,q,r,held);
 RETURN NEW;
END; $$;
CREATE TRIGGER load_attempt AFTER INSERT OR UPDATE ON researchdock.attempts
 FOR EACH ROW EXECUTE FUNCTION researchdock.capture_load_event();
CREATE TRIGGER load_job AFTER INSERT OR UPDATE ON researchdock.jobs
 FOR EACH ROW EXECUTE FUNCTION researchdock.capture_load_event();
