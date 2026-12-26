-- A station owns one durable local journal. Never share this file over a network filesystem.
CREATE TABLE station (id INTEGER PRIMARY KEY CHECK(id=1), demo INTEGER NOT NULL, utc_offset INTEGER NOT NULL CHECK (demo=1 OR utc_offset=0)) STRICT;
CREATE TABLE users (
    username TEXT PRIMARY KEY, credential TEXT NOT NULL,
    role TEXT NOT NULL CHECK (role IN ('admin','operator')),
    enabled INTEGER NOT NULL DEFAULT 1 CHECK(enabled IN (0,1))
) STRICT;
CREATE TABLE vessels (id TEXT PRIMARY KEY, label TEXT NOT NULL) STRICT;
CREATE TABLE access (
    username TEXT NOT NULL REFERENCES users(username), vessel TEXT NOT NULL REFERENCES vessels(id),
    PRIMARY KEY(username,vessel)
) STRICT;
CREATE TABLE sessions (
    hash TEXT PRIMARY KEY, username TEXT NOT NULL REFERENCES users(username),
    csrf TEXT NOT NULL, expires INTEGER NOT NULL
) STRICT;
CREATE INDEX session_expiry ON sessions(expires);
CREATE TABLE devices (
    id INTEGER PRIMARY KEY, hash TEXT NOT NULL UNIQUE, vessel TEXT NOT NULL REFERENCES vessels(id),
    source TEXT NOT NULL, scope TEXT NOT NULL CHECK(scope IN ('telemetry','control')),
    enabled INTEGER NOT NULL DEFAULT 1 CHECK(enabled IN (0,1))
) STRICT;
CREATE TABLE audit (
    id INTEGER PRIMARY KEY, utc INTEGER NOT NULL, actor TEXT NOT NULL,
    action TEXT NOT NULL, target TEXT NOT NULL
) STRICT;
CREATE TABLE events (
    id INTEGER PRIMARY KEY, vessel TEXT NOT NULL REFERENCES vessels(id), source TEXT NOT NULL,
    epoch INTEGER NOT NULL CHECK(epoch>=0), seq INTEGER NOT NULL CHECK(seq>0),
    kind TEXT NOT NULL, schema_id TEXT NOT NULL, utc INTEGER NOT NULL,
    data TEXT NOT NULL CHECK(json_valid(data)), published INTEGER NOT NULL DEFAULT 0,
    UNIQUE(vessel,source,epoch,seq)
) STRICT;
CREATE INDEX event_type ON events(vessel,kind,id);
CREATE INDEX event_schema ON events(schema_id,id);
CREATE INDEX publication ON events(id) WHERE published=1;
CREATE TABLE checkpoints (
    vessel TEXT NOT NULL, source TEXT NOT NULL, epoch INTEGER NOT NULL, ack INTEGER NOT NULL,
    PRIMARY KEY(vessel,source,epoch)
) STRICT;
CREATE TABLE credits (
    event INTEGER PRIMARY KEY REFERENCES events(id), vessel TEXT NOT NULL REFERENCES vessels(id),
    product TEXT NOT NULL, collection TEXT NOT NULL, UNIQUE(vessel,product,collection)
) STRICT;
CREATE TABLE artifacts (
    sha TEXT NOT NULL, kind TEXT NOT NULL CHECK(kind IN ('map','ota')),
    data BLOB NOT NULL, manifest TEXT NOT NULL, PRIMARY KEY(sha,kind)
) STRICT;
CREATE TABLE tasks (
    id INTEGER PRIMARY KEY, vessel TEXT NOT NULL REFERENCES vessels(id),
    kind TEXT NOT NULL CHECK(kind IN ('command','activate','ota','map','level')),
    issued INTEGER NOT NULL, expires INTEGER NOT NULL, digest TEXT NOT NULL,
    metadata TEXT NOT NULL CHECK(json_valid(metadata)), signature TEXT NOT NULL DEFAULT '',
    state TEXT NOT NULL DEFAULT 'draft' CHECK(state IN ('draft','queued','received','staged','applied','rejected','rollback')),
    detail TEXT NOT NULL DEFAULT '', next_byte INTEGER NOT NULL DEFAULT 0
) STRICT;
CREATE INDEX outstanding ON tasks(vessel,state,expires);
CREATE UNIQUE INDEX signed_grants ON tasks(vessel,kind,json_extract(metadata,'$.authority_epoch'),json_extract(metadata,'$.seq')) WHERE kind IN ('command','activate');
CREATE TABLE attempts (name TEXT PRIMARY KEY, failures INTEGER NOT NULL, start INTEGER NOT NULL) STRICT;
PRAGMA user_version=1;
