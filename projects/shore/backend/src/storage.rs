//! Schema version, station scope and signing keys live on a private volume.
use super::*;
use rand_core::{OsRng, RngCore};
use std::{fs, io::Write, path::Path};

type Setup<T> = std::result::Result<T, Box<dyn std::error::Error>>;

pub struct Keys {
    pub command: [u8; 32],
    pub release: [u8; 32],
    pub activation: [u8; 32],
}
impl Keys {
    pub fn public(&self) -> blue_edge::Keys {
        blue_edge::Keys {
            command: blue_edge::public_key(&self.command),
            release: blue_edge::public_key(&self.release),
            activation: blue_edge::public_key(&self.activation),
        }
    }
}
pub fn open(home: &Path) -> rusqlite::Result<Connection> {
    let db = Connection::open_with_flags(
        home.join("station.sqlite3"),
        rusqlite::OpenFlags::SQLITE_OPEN_READ_WRITE,
    )?;
    db.busy_timeout(std::time::Duration::from_secs(3))?;
    db.execute_batch("PRAGMA foreign_keys=ON; PRAGMA synchronous=FULL;")?;
    Ok(db)
}

fn migrate(db: &mut Connection, create: bool) -> Setup<()> {
    db.execute_batch("PRAGMA journal_mode=WAL; PRAGMA synchronous=FULL; PRAGMA foreign_keys=ON;")?;
    let tx = db.transaction_with_behavior(rusqlite::TransactionBehavior::Immediate)?;
    let version = tx.query_row("PRAGMA user_version", [], |r| r.get::<_, i64>(0))?;
    match version {
        0 if create => tx.execute_batch(include_str!("../migrations/001.sql"))?,
        1..=5 => {}
        _ => return Err("unknown schema version, restore a compatible station backup".into()),
    }
    if version < 2 {
        tx.execute_batch(include_str!("../migrations/002.sql"))?;
    }
    if version < 3 {
        tx.execute_batch(include_str!("../migrations/003.sql"))?;
    }
    if version < 4 {
        tx.execute_batch(include_str!("../migrations/004.sql"))?;
    }
    if version < 5 {
        tx.execute_batch(include_str!("../migrations/005.sql"))?;
    }
    tx.commit()?;
    Ok(())
}

/// Refuse world-readable storage or accidental reuse of demo state.
fn private(home: &Path) -> Setup<()> {
    #[cfg(unix)]
    {
        use std::os::unix::fs::PermissionsExt;
        if fs::metadata(home)?.permissions().mode() & 0o077 != 0 {
            return Err("station directory must have mode 0700".into());
        }
    }
    if home.is_symlink() {
        return Err("use a private station directory".into());
    }
    Ok(())
}
pub fn start(home: &Path, demo: bool) -> Setup<Keys> {
    private(home)?;
    let mut db = open(home)?;
    migrate(&mut db, false)?;
    let (mode, offset): (bool, i64) =
        db.query_row("SELECT demo,utc_offset FROM station WHERE id=1", [], |r| {
            Ok((r.get(0)?, r.get(1)?))
        })?;
    if mode != demo || (!mode && offset != 0) {
        return Err("station mode mismatch, never share real data with a demo".into());
    }
    if demo {
        // No schema or budget changes in a real station. Keep a single
        // simulation window across process restart and all demo sessions.
        db.execute_batch(
            "CREATE TABLE IF NOT EXISTS demo_gateway (id INTEGER PRIMARY KEY CHECK(id=1), state TEXT NOT NULL);",
        )?;
    }
    let load = |name: &str| -> Setup<[u8; 32]> {
        fs::read(home.join(format!("{name}.key")))?
            .try_into()
            .map_err(|_| "invalid key length".into())
    };
    let keys = Keys {
        command: load("command")?,
        release: load("release")?,
        activation: load("activation")?,
    };
    let k = keys.public();
    let saved: Value = serde_json::from_slice(&fs::read(home.join("public-keys.json"))?)?;
    if saved
        != json!({"command":hex::encode(k.command),"release":hex::encode(k.release),"activation":hex::encode(k.activation)})
    {
        return Err("signing identity mismatch".into());
    }
    Ok(keys)
}

pub fn init(home: &Path, admin: &str, demo: bool, stdin: bool, epoch: Option<&str>) -> Setup<()> {
    let offset = match epoch {
        Some(e) if demo && (1..=4102444800).contains(&e.parse::<i64>()?) => {
            e.parse::<i64>()? - utc()
        }
        Some(_) => return Err("valid --demo-utc requires --demo".into()),
        None => 0,
    };
    auth::username(admin).map_err(|_| "invalid administrator name")?;
    if home.exists() {
        return Err("choose a new, private station directory".into());
    }
    let credential = new_password(stdin, false)?;
    create(home, admin, demo, offset, credential)
}

fn new_password(stdin: bool, short_demo: bool) -> Setup<String> {
    let password = if stdin {
        let mut line = String::new();
        std::io::stdin().read_line(&mut line)?;
        line.trim_end_matches(['\r', '\n']).to_owned()
    } else {
        let a = rpassword::prompt_password("Administrator password (15-256 characters): ")?;
        if a != rpassword::prompt_password("Repeat password: ")? {
            return Err("passwords differ".into());
        }
        a
    };
    if short_demo && !password.trim().is_empty() && password.len() <= 256 {
        return auth::encode(&password).map_err(|_| "unable to hash demo credential".into());
    }
    let credential =
        auth::hash(&password).map_err(|_| "choose a password of 15 to 256 characters")?;
    Ok(credential)
}

/// Possession of the private station volume is required for account recovery.
/// Resetting an enabled administrator invalidates every session for that identity.
pub fn password(home: &Path, admin: &str, demo: bool, stdin: bool, short_demo: bool) -> Setup<()> {
    start(home, demo)?;
    if short_demo && !demo {
        return Err("short passwords are restricted to loopback demonstrations".into());
    }
    let credential = new_password(stdin, short_demo && demo)?;
    let mut db = open(home)?;
    let tx = db.transaction_with_behavior(rusqlite::TransactionBehavior::Immediate)?;
    if tx.execute(
        "UPDATE users SET credential=? WHERE username=? AND role='admin' AND enabled=1",
        params![credential, admin],
    )? != 1
    {
        return Err("no matching enabled administrator".into());
    }
    tx.execute("DELETE FROM sessions WHERE username=?", [admin])?;
    tx.execute("DELETE FROM attempts WHERE name=?", [admin])?;
    tx.execute("INSERT INTO audit(utc,actor,action,target) SELECT ?+utc_offset,'station-console','password_changed',? FROM station WHERE id=1",params![utc(),admin])?;
    tx.commit()?;
    eprintln!("Administrator password updated and prior sessions revoked.");
    Ok(())
}

fn create(home: &Path, admin: &str, demo: bool, offset: i64, credential: String) -> Setup<()> {
    let mut builder = fs::DirBuilder::new();
    #[cfg(unix)]
    {
        use std::os::unix::fs::DirBuilderExt;
        builder.mode(0o700);
    }
    builder.create(home)?;
    private(home)?;
    fs::create_dir(home.join("map-pins"))?;
    let mut public = json!({});
    for name in ["release", "command", "activation"] {
        let mut secret = [0u8; 32];
        OsRng.fill_bytes(&mut secret);
        let mut file = fs::OpenOptions::new()
            .create_new(true)
            .write(true)
            .open(home.join(format!("{name}.key")))?;
        file.write_all(&secret)?;
        file.sync_all()?;
        public[name] = json!(hex::encode(blue_edge::public_key(&secret)));
    }
    fs::write(
        home.join("public-keys.json"),
        serde_json::to_vec_pretty(&public)?,
    )?;
    let mut db = Connection::open(home.join("station.sqlite3"))?;
    migrate(&mut db, true)?;
    let tx = db.transaction()?;
    tx.execute("INSERT INTO station VALUES(1,?,?)", params![demo, offset])?;
    tx.execute(
        "INSERT INTO users(username,credential,role) VALUES(?,?,'admin')",
        params![admin, credential],
    )?;
    tx.execute(
        "INSERT INTO audit(utc,actor,action,target) VALUES(?,?,'init','station')",
        params![utc() + offset, admin],
    )?;
    if demo {
        tx.execute(
            "INSERT INTO vessels VALUES('sc01','SC-01 simulated vessel')",
            [],
        )?;
    }
    tx.commit()?;
    eprintln!("Station initialized. Keep this entire private directory out of source control.");
    Ok(())
}
