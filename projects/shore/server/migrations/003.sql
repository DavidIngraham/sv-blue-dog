-- Simulation-only duplex budgets persist across browser refresh and reconnect.
CREATE TABLE IF NOT EXISTS budgets (
    vessel TEXT NOT NULL REFERENCES vessels(id), link TEXT NOT NULL,
    start INTEGER NOT NULL, used INTEGER NOT NULL, total INTEGER NOT NULL,
    PRIMARY KEY(vessel,link)
) STRICT;
CREATE TABLE IF NOT EXISTS previews (
    task INTEGER PRIMARY KEY REFERENCES tasks(id),
    epoch INTEGER NOT NULL, link TEXT NOT NULL, until_utc INTEGER NOT NULL
) STRICT;
PRAGMA user_version=3;
