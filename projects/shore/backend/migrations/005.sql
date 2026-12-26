-- Only isolated demos use this outbox. A device disposition is distinct
-- from a task receipt delivered to Operations over the simulated return link.
CREATE TABLE IF NOT EXISTS demo_outbox (
    task INTEGER PRIMARY KEY REFERENCES tasks(id),
    epoch INTEGER NOT NULL,
    receipt TEXT NOT NULL
) STRICT;
PRAGMA user_version=5;
