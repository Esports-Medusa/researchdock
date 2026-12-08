-- Service state is separate from finite Job attempts; old migrations stay intact.
CREATE TABLE researchdock.services (
 id uuid PRIMARY KEY, user_id text NOT NULL REFERENCES researchdock.principals(id),
 project_id text NOT NULL CHECK(project_id='example'), target text NOT NULL CHECK(target='local'),
 request jsonb NOT NULL, revision_id uuid NOT NULL,
 desired text NOT NULL CHECK(desired IN ('RUNNING','STOPPED','DELETED')),
 generation integer NOT NULL CHECK(generation>0), current_operation uuid,
 last_stable_revision uuid, previous_stable_revision uuid,
 route_enabled boolean NOT NULL DEFAULT false,
 cleanup jsonb, created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 updated_at timestamptz NOT NULL DEFAULT clock_timestamp()
);
CREATE TABLE researchdock.service_operations (
 id uuid PRIMARY KEY, service_id uuid NOT NULL REFERENCES researchdock.services(id),
 kind text NOT NULL CHECK(kind IN ('DEPLOY','STOP','DELETE')),
 generation integer NOT NULL, revision_id uuid NOT NULL,
 state text NOT NULL CHECK(state IN ('PENDING','RUNNING','SUCCEEDED','FAILED','UNKNOWN')),
 reason text, actor text NOT NULL, superseded_by uuid,
 accepted_at timestamptz NOT NULL DEFAULT clock_timestamp(), claimed_at timestamptz,
 completed_at timestamptz, deadline timestamptz
);
CREATE UNIQUE INDEX service_one_active_operation ON researchdock.service_operations(service_id)
 WHERE state IN ('PENDING','RUNNING');
ALTER TABLE researchdock.services ADD FOREIGN KEY(current_operation) REFERENCES researchdock.service_operations(id);
CREATE TABLE researchdock.service_runtimes (
 id uuid PRIMARY KEY, service_id uuid NOT NULL REFERENCES researchdock.services(id),
 project_id text NOT NULL, node_id text NOT NULL REFERENCES researchdock.nodes(id),
 revision_id uuid NOT NULL, generation integer NOT NULL,
 cpu integer NOT NULL CHECK(cpu=1),memory_mb integer NOT NULL CHECK(memory_mb=256),
 held boolean NOT NULL DEFAULT true, agent_id text NOT NULL, lease_token uuid NOT NULL,
 lease_until timestamptz NOT NULL, sequence bigint NOT NULL DEFAULT 0,
 observation jsonb, observation_at timestamptz,
 health text NOT NULL DEFAULT 'NOT_CHECKED', successes integer NOT NULL DEFAULT 0,
 failures integer NOT NULL DEFAULT 0, logs jsonb, logs_at timestamptz, log_error text,
 drained boolean NOT NULL DEFAULT true, command_unknown boolean NOT NULL DEFAULT false,
 released_at timestamptz, CHECK(held=(released_at IS NULL))
);
CREATE UNIQUE INDEX service_one_held_instance ON researchdock.service_runtimes(project_id) WHERE held;
CREATE TABLE researchdock.service_requests (
 owner_id text NOT NULL, route text NOT NULL, key text NOT NULL, body jsonb NOT NULL,
 service_id uuid NOT NULL REFERENCES researchdock.services(id), operation_id uuid NOT NULL REFERENCES researchdock.service_operations(id),
 PRIMARY KEY(owner_id,route,key)
);
CREATE TABLE researchdock.service_events (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 service_id uuid NOT NULL REFERENCES researchdock.services(id), runtime_id uuid,
 operation_id uuid, generation integer NOT NULL, actor text NOT NULL,
 event text NOT NULL, evidence jsonb NOT NULL DEFAULT '{}',
 at timestamptz NOT NULL DEFAULT clock_timestamp()
);
CREATE UNIQUE INDEX service_release_once ON researchdock.service_events(runtime_id) WHERE event='RELEASED';
CREATE FUNCTION researchdock.guard_service_operation() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF OLD.state IN ('SUCCEEDED','FAILED','UNKNOWN') AND NEW.state IS DISTINCT FROM OLD.state THEN
  RAISE EXCEPTION 'Service operation history is immutable' USING ERRCODE='23514';
 END IF;
 RETURN NEW;
END; $$;
CREATE TRIGGER service_operation_history BEFORE UPDATE ON researchdock.service_operations
 FOR EACH ROW EXECUTE FUNCTION researchdock.guard_service_operation();
