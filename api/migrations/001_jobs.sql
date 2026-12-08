CREATE TABLE researchdock.principals (
    id text PRIMARY KEY CHECK (length(id) BETWEEN 1 AND 128)
);

CREATE TABLE researchdock.jobs (
    id uuid PRIMARY KEY,
    queue_order bigint GENERATED ALWAYS AS IDENTITY UNIQUE,
    user_id text NOT NULL REFERENCES researchdock.principals(id),
    idempotency_key text NOT NULL CHECK (
        length(idempotency_key) BETWEEN 1 AND 128
        AND idempotency_key ~ '^[ -~]+$' AND length(btrim(idempotency_key)) > 0
    ),
    status text NOT NULL DEFAULT 'QUEUED' CHECK (status = 'QUEUED'),
    created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    request jsonb NOT NULL,
    UNIQUE (user_id, idempotency_key),
    CHECK (COALESCE(
        jsonb_typeof(request) = 'object'
        AND request ?& ARRAY['template','version','dataset_id','parameters','environment','cpu','memory_mb','time_limit_s']
        AND request - ARRAY['template','version','dataset_id','parameters','environment','cpu','memory_mb','time_limit_s'] = '{}'::jsonb
        AND request->'template' = '"statistics"'::jsonb
        AND request->'version' = '"v1"'::jsonb
        AND request->'dataset_id' = '"synthetic-v1"'::jsonb
        AND request->'parameters' = '{}'::jsonb
        AND request->>'environment' IN ('local','cloud')
        AND jsonb_typeof(request->'cpu') = 'number'
        AND request->>'cpu' ~ '^[0-9]+$' AND (request->>'cpu')::numeric BETWEEN 1 AND 2
        AND jsonb_typeof(request->'memory_mb') = 'number'
        AND request->>'memory_mb' ~ '^[0-9]+$' AND (request->>'memory_mb')::numeric BETWEEN 128 AND 1024
        AND jsonb_typeof(request->'time_limit_s') = 'number'
        AND request->>'time_limit_s' ~ '^[0-9]+$' AND (request->>'time_limit_s')::numeric BETWEEN 1 AND 300,
        false))
);
