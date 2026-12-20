-- Legacy private rows stay private. A historical arrival UTC or disposition
-- cannot be reconstructed from acquisition time alone.
ALTER TABLE events ADD COLUMN received INTEGER;
CREATE INDEX fleet_status ON events(vessel,kind,schema_id,utc DESC,id DESC);
CREATE TABLE fleet (id INTEGER PRIMARY KEY CHECK(id=1), state TEXT NOT NULL CHECK(json_valid(state))) STRICT;
CREATE TABLE task_changes (
  id INTEGER PRIMARY KEY, task INTEGER NOT NULL REFERENCES tasks(id), utc INTEGER NOT NULL,
  state TEXT NOT NULL, detail TEXT NOT NULL, offset INTEGER NOT NULL
) STRICT;
CREATE INDEX task_change_times ON task_changes(task,utc DESC,id DESC);
CREATE TABLE public_changes (
  id INTEGER PRIMARY KEY, event INTEGER NOT NULL REFERENCES events(id), utc INTEGER NOT NULL,
  published INTEGER NOT NULL CHECK(published IN (0,1))
) STRICT;
PRAGMA user_version=4;
