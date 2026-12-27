-- Run once as owner in a separate, empty opshub_recovery database.
BEGIN;
DO $$ BEGIN
  IF current_database() <> 'opshub_recovery' OR current_user='opshub_archiver' THEN
    RAISE EXCEPTION 'Use the separate recovery database owner';
  END IF;
END $$;
CREATE SCHEMA recovery;
CREATE TABLE recovery.archives (
    id uuid PRIMARY KEY,
    captured timestamptz NOT NULL DEFAULT now(),
    document jsonb NOT NULL
);
CREATE TABLE recovery.restores (
    id uuid PRIMARY KEY,
    archive uuid NOT NULL REFERENCES recovery.archives(id)
);
CREATE TABLE recovery.incidents (
    restore uuid REFERENCES recovery.restores(id),
    id integer,
    title text NOT NULL, description text NOT NULL, severity integer NOT NULL,
    priority integer NOT NULL, status text NOT NULL, assignee integer,
    created_at timestamptz NOT NULL,
    PRIMARY KEY (restore,id)
);
CREATE TABLE recovery.events (
    restore uuid REFERENCES recovery.restores(id),
    id integer, incident_id integer NOT NULL, actor integer NOT NULL,
    action text NOT NULL, created_at timestamptz NOT NULL,
    PRIMARY KEY (restore,id),
    FOREIGN KEY (restore,incident_id) REFERENCES recovery.incidents(restore,id)
);
GRANT USAGE ON SCHEMA recovery TO opshub_archiver;
GRANT SELECT, INSERT ON ALL TABLES IN SCHEMA recovery TO opshub_archiver;
COMMIT;
