-- Explicit publication of a track never grants access to the underlying status.
ALTER TABLE events ADD COLUMN track_published INTEGER NOT NULL DEFAULT 0 CHECK(track_published IN(0,1));
CREATE INDEX visible_tracks ON events(id) WHERE track_published=1;
PRAGMA user_version=2;
