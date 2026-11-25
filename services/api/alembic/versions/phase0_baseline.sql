BEGIN;

CREATE TABLE projects (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    slug text NOT NULL UNIQUE CHECK (slug ~ '^[a-z0-9]+(-[a-z0-9]+)*$'),
    name text NOT NULL CHECK (btrim(name) <> ''),
    created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE model_versions (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    model_key text NOT NULL CHECK (btrim(model_key) <> ''),
    version text NOT NULL CHECK (btrim(version) <> ''),
    artifact_uri text NOT NULL CHECK (btrim(artifact_uri) <> ''),
    artifact_sha256 text NOT NULL CHECK (artifact_sha256 ~ '^[a-f0-9]{64}$'),
    created_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (model_key, version)
);

CREATE TABLE inference_jobs (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id uuid NOT NULL REFERENCES projects(id),
    model_version_id uuid NOT NULL REFERENCES model_versions(id),
    idempotency_key text NOT NULL CHECK (btrim(idempotency_key) <> ''),
    input_uri text NOT NULL CHECK (btrim(input_uri) <> ''),
    status text NOT NULL DEFAULT 'queued'
        CHECK (status IN ('queued', 'running', 'succeeded', 'failed')),
    result_uri text,
    error_code text,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (project_id, idempotency_key),
    CHECK (
        (status IN ('queued', 'running') AND result_uri IS NULL AND error_code IS NULL)
        OR (status = 'succeeded' AND result_uri IS NOT NULL AND error_code IS NULL)
        OR (status = 'failed' AND result_uri IS NULL AND error_code IS NOT NULL)
    )
);

CREATE INDEX inference_jobs_project_created_idx ON inference_jobs (project_id, created_at DESC);
CREATE INDEX inference_jobs_model_version_idx ON inference_jobs (model_version_id);

COMMIT;
