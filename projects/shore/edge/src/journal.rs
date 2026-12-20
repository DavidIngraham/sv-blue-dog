//! Durable device and gateway queue. A connection is a handle, not a boot.
//! Simulate power interruption explicitly with Edge::restart. A single writer
//! obtains SQLite's immediate transaction before evaluating any command.

use super::*;
use rusqlite::{Connection, OptionalExtension, Transaction, TransactionBehavior, params};
use std::path::Path;
use std::time::{SystemTime, UNIX_EPOCH};

fn sql(n: u64) -> Result<i64> {
    i64::try_from(n).map_err(err)
}
fn err(e: impl std::fmt::Display) -> String {
    e.to_string()
}
fn encode(v: &impl Serialize) -> Result<String> {
    serde_json::to_string(v).map_err(err)
}
fn decode<T: serde::de::DeserializeOwned>(s: &str) -> Result<T> {
    serde_json::from_str(s).map_err(err)
}

const DDL: &str = "
PRAGMA journal_mode=WAL;
PRAGMA synchronous=FULL;
CREATE TABLE IF NOT EXISTS state(id INTEGER PRIMARY KEY CHECK(id=1), body TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS journal(
 id INTEGER PRIMARY KEY,source TEXT,epoch INTEGER,seq INTEGER,kind TEXT,body TEXT,
 delivered INTEGER DEFAULT 0, UNIQUE(source,epoch,seq));
CREATE INDEX IF NOT EXISTS pending ON journal(delivered,kind,id);
CREATE INDEX IF NOT EXISTS pending_sequence ON journal(delivered,epoch,seq,source);
CREATE INDEX IF NOT EXISTS status_sequence ON journal(delivered,kind,epoch,seq,source);
CREATE INDEX IF NOT EXISTS acquired_status ON journal(json_extract(body,'$.utc_s')) WHERE kind='status';
CREATE TABLE IF NOT EXISTS priority(source TEXT PRIMARY KEY,epoch INTEGER,seq INTEGER);
CREATE TABLE IF NOT EXISTS last_batch(id INTEGER PRIMARY KEY,head INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS chunks(task INTEGER,offset INTEGER,bytes BLOB,PRIMARY KEY(task,offset));
CREATE TABLE IF NOT EXISTS outcomes(id INTEGER PRIMARY KEY,signature TEXT,receipt TEXT);";

#[derive(Clone, Serialize, Deserialize)]
struct Trial {
    grant: Task,
    start: u64,
    deadline: u64,
}

#[derive(Serialize, Deserialize)]
struct State {
    vessel: String,
    config: String,
    keyset: String,
    epoch: u64,
    command_seq: u64,
    activation_seq: u64,
    aborted: bool,
    helm_fault: bool,
    qualified: bool,
    mode: String,
    last_command: Option<Value>,
    #[serde(default)]
    last_command_utc: Option<u64>,
    #[serde(default)]
    command_expires_utc: Option<u64>,
    running: Value,
    trial: Option<Trial>,
    stage: Option<Task>,
    map: Option<Task>,
    previous_map: Option<Task>,
    #[serde(default)]
    max_revision: u64,
    #[serde(default)]
    route_pin: Option<String>,
    #[serde(default)]
    reader_generation: u64,
    level: Option<Task>,
    map_offer: Option<Task>,
    ota_offer: Option<Task>,
    last_outcome: Option<Receipt>,
}
impl State {
    fn new(vessel: &str, config: &str, keyset: String) -> Self {
        Self {
            vessel: vessel.into(),
            config: config.into(),
            keyset,
            epoch: 1,
            command_seq: 0,
            activation_seq: 0,
            aborted: false,
            helm_fault: false,
            qualified: false,
            mode: "hold".into(),
            last_command: None,
            last_command_utc: None,
            command_expires_utc: None,
            running: json!({"version":1,"slot":0,"sha256":sha256(FACTORY.as_bytes())}),
            trial: None,
            stage: None,
            map: None,
            previous_map: None,
            max_revision: 0,
            route_pin: None,
            reader_generation: 0,
            level: None,
            map_offer: None,
            ota_offer: None,
            last_outcome: None,
        }
    }
    fn image(&self, t: &Task) -> Result<()> {
        let m = &t.metadata;
        require(
            m["serial"] == self.vessel
                && m["hardware"] == "VC1-U575"
                && m["model"] == "VC1"
                && m["baseline_sha256"] == self.running["sha256"]
                && m["recovery_sha256"] == sha256(FACTORY.as_bytes())
                && num(m, "version")? > num(&self.running, "version")?
                && m["slot"] != self.running["slot"]
                && t.sha256 != self.running["sha256"],
            "wrong baseline, slot, version or equipment",
        )
    }
    fn mount(&self, t: &Task) -> Result<()> {
        let m = &t.metadata;
        require(
            super::next_chart(num(m, "revision")?, self.max_revision),
            "nonmonotonic generation",
        )?;
        if let Some(active) = &self.map {
            require(
                m["reach_id"] == active.metadata["reach_id"]
                    && m["datum"] == active.metadata["datum"]
                    && num(m, "revision")? > num(&active.metadata, "revision")?,
                "chart rollback or scope change",
            )?;
        }
        Ok(())
    }
    fn enrollment(&self, t: &Task, link: Link, now: u64, keys: &Keys) -> Result<()> {
        t.verify(keys)?;
        require(
            t.vessel_id == self.vessel && t.metadata["config_id"] == self.config,
            "wrong vessel or configuration",
        )?;
        require(
            // v1 grants use the half-open interval [issued, expires).
            // A maximum permissible age never extends a shorter grant.
            t.issued_utc <= now && now < t.expires_utc,
            "expired or future task",
        )?;
        require(link.carries(&t.kind), "path unavailable for task")?;
        Ok(())
    }
    fn safety_stop(&mut self) {
        self.mode = "hold".into();
        self.qualified = false;
        self.last_command = None;
        self.last_command_utc = None;
        self.command_expires_utc = None;
    }
    fn boot(&mut self) -> Result<()> {
        self.epoch = self.epoch.checked_add(1).ok_or("boot epoch exhausted")?;
        self.route_pin = None;
        self.command_seq = 0;
        self.activation_seq = 0;
        self.safety_stop();
        Ok(())
    }
}

impl Receipt {
    fn new(state: &str, detail: &str, next_byte: u64) -> Self {
        Self {
            state: state.into(),
            detail: detail.into(),
            next_byte,
        }
    }
}

fn result(tx: &Transaction<'_>, task: &Task) -> Result<Option<Receipt>> {
    let existing: Option<(String, String)> = tx
        .query_row(
            "SELECT signature,receipt FROM outcomes WHERE id=?1",
            [sql(task.id)?],
            |row| Ok((row.get(0)?, row.get(1)?)),
        )
        .optional()
        .map_err(err)?;
    if let Some((prior, receipt)) = existing {
        require(prior == task.signature, "task identity conflict")?;
        return Ok(Some(decode(&receipt)?));
    }
    Ok(None)
}

fn remember(tx: &Transaction<'_>, s: &mut State, t: &Task, r: Receipt) -> Result<Receipt> {
    tx.execute("INSERT INTO outcomes VALUES (?1,?2,?3) ON CONFLICT(id) DO UPDATE SET receipt=excluded.receipt",
        params![sql(t.id)?,t.signature,encode(&r)?]).map_err(err)?;
    s.last_outcome = Some(r.clone());
    Ok(r)
}

fn offset(tx: &Transaction<'_>, t: &Task) -> Result<u64> {
    tx.query_row(
        "SELECT COALESCE(max(offset+length(bytes)),0) FROM chunks WHERE task=?1",
        [sql(t.id)?],
        |r| r.get::<_, i64>(0),
    )
    .map_err(err)?
    .try_into()
    .map_err(err)
}
fn read_all(tx: &Transaction<'_>, t: &Task) -> Result<Vec<u8>> {
    let mut stmt = tx
        .prepare("SELECT offset,bytes FROM chunks WHERE task=?1 ORDER BY offset")
        .map_err(err)?;
    let mut rows = stmt.query([sql(t.id)?]).map_err(err)?;
    let mut body = Vec::new();
    while let Some(row) = rows.next().map_err(err)? {
        let data: Vec<u8> = row.get(1).map_err(err)?;
        require(
            row.get::<_, i64>(0).map_err(err)? == body.len() as i64
                && data.len() <= CHUNK
                && body.len() + data.len() <= MAX_ARTIFACT as usize,
            "broken chunk chain",
        )?;
        body.extend(data);
    }
    require(
        body.len() as u64 == num(&t.metadata, "bytes")? && sha256(&body) == t.sha256,
        "whole artifact digest failed",
    )?;
    Ok(body)
}

/// One durable simulated vessel. Its key fingerprints, configuration and
/// vessel identity stay fixed across handle reopen and explicit power loss.
pub struct Edge {
    db: Connection,
    keys: Keys,
    vessel: String,
    config: String,
}

/// Verified local reader handoff. The host owns the immutable external-media
/// snapshot. A VC1 client uses ReadAt on those bytes and still checks its
/// chart policy, passage, observed position and return-energy envelope.
pub struct InstalledRegion {
    bytes: Vec<u8>,
    pin: blue_sailing::region::Approval,
    boot: u64,
    digest: String,
    generation: u64,
    vessel: String,
    config: String,
}
impl InstalledRegion {
    pub fn assigned_to(&self, vessel: &str, config: &str) -> bool {
        self.vessel == vessel && self.config == config
    }
    pub fn bytes(&self) -> &[u8] {
        &self.bytes
    }
    pub fn pin(&self) -> blue_sailing::region::Approval {
        self.pin
    }
    pub fn boot(&self) -> u64 {
        self.boot
    }
}

fn reader(s: &State, now: u64, boot: u64, digest: &str) -> Result<()> {
    let t = s.map.as_ref().ok_or("no installed chart")?;
    require(
        s.epoch == boot
            && s.trial.is_none()
            && t.sha256 == digest
            && now >= num(&t.metadata, "valid_from")?
            && now < num(&t.metadata, "valid_to")?,
        "chart boot, validity or reader mismatch",
    )
}

impl Edge {
    /// Pin a *completed* chart on a fresh local request. This is an inhibited
    /// reader, never admission of a route or approval of a new revision.
    pub fn acquire_region(&mut self, now: u64, boot: u64, digest: &str) -> Result<InstalledRegion> {
        self.expire(now)?;
        self.update(|tx, s| {
            reader(s, now, boot, digest)?;
            let t = s.map.as_ref().ok_or("no installed chart")?;
            t.verify(&self.keys)?;
            require(
                t.vessel_id == s.vessel
                    && t.metadata["config_id"] == s.config
                    && s.route_pin.as_deref().is_none_or(|pin| pin == digest),
                "chart binding mismatch",
            )?;
            let bytes = read_all(tx, t)?;
            verify_map(&bytes, t)?;
            let pin = blue_sailing::region::Approval {
                sha256: unhex::<32>(digest)?,
                revision: u32::try_from(num(&t.metadata, "revision")?).map_err(err)?,
                crc32: u32::try_from(num(&t.metadata, "crc32")?).map_err(err)?,
            };
            s.route_pin = Some(digest.to_owned());
            s.reader_generation = s
                .reader_generation
                .checked_add(1)
                .ok_or("reader generation exhausted")?;
            Ok(InstalledRegion {
                bytes,
                pin,
                boot,
                digest: digest.to_owned(),
                generation: s.reader_generation,
                vessel: s.vessel.clone(),
                config: s.config.clone(),
            })
        })
    }
    /// Invalidated on explicit release, boot, firmware trial or expiry.
    pub fn check_reader(&self, now: u64, image: &InstalledRegion) -> Result<()> {
        let s = self.state()?;
        reader(&s, now, image.boot, &image.digest)?;
        require(
            s.route_pin.as_ref() == Some(&image.digest)
                && s.reader_generation == image.generation
                && image.assigned_to(&s.vessel, &s.config),
            "reader no longer pinned",
        )
    }
    pub fn open(path: impl AsRef<Path>, vessel: &str, config: &str, keys: Keys) -> Result<Self> {
        require(valid_id(vessel) && valid_id(config), "invalid vessel")?;
        require(
            keys.command != keys.release
                && keys.command != keys.activation
                && keys.activation != keys.release,
            "role keys must differ",
        )?;
        for key in [keys.command, keys.activation, keys.release] {
            require(
                !VerifyingKey::from_bytes(&key).map_err(err)?.is_weak(),
                "invalid role public key",
            )?;
        }
        let db = Connection::open(path).map_err(err)?;
        db.execute_batch(DDL).map_err(err)?;
        let keyset = sha256(&[keys.release, keys.activation, keys.command].concat());
        let initial = State::new(vessel, config, keyset.clone());
        db.execute(
            "INSERT OR IGNORE INTO state VALUES(1,?1)",
            [encode(&initial)?],
        )
        .map_err(err)?;
        let edge = Self {
            db,
            keys,
            vessel: vessel.into(),
            config: config.into(),
        };
        let saved = edge.state()?;
        require(
            saved.vessel == vessel && saved.config == config && saved.keyset == keyset,
            "device or trust identity changed",
        )?;
        Ok(edge)
    }
    fn state(&self) -> Result<State> {
        decode(
            &self
                .db
                .query_row("SELECT body FROM state WHERE id=1", [], |r| {
                    r.get::<_, String>(0)
                })
                .map_err(err)?,
        )
    }
    fn update<T>(&self, f: impl FnOnce(&Transaction<'_>, &mut State) -> Result<T>) -> Result<T> {
        let tx =
            Transaction::new_unchecked(&self.db, TransactionBehavior::Immediate).map_err(err)?;
        let mut s = self.state()?;
        let r = f(&tx, &mut s)?;
        tx.execute("UPDATE state SET body=?1 WHERE id=1", [encode(&s)?])
            .map_err(err)?;
        tx.commit().map_err(err)?;
        Ok(r)
    }
    /// Journal before transmission. Retry is idempotent even after a gateway restart.
    pub fn record(&mut self, e: &Event) -> Result<bool> {
        e.validate()?;
        let body = encode(e)?;
        require(
            e.config_id == self.config
                && e.vessel_id == self.vessel
                && [&e.source_id, &e.clock_id, &e.schema, &e.kind]
                    .iter()
                    .all(|s| valid_id(s))
                && [e.epoch, e.seq, e.utc_s]
                    .iter()
                    .all(|&n| n > 0 && n <= i64::MAX as u64)
                && e.payload.is_object()
                && body.len() <= 256 * 1024,
            "invalid record",
        )?;
        let tx = self
            .db
            .transaction_with_behavior(TransactionBehavior::Immediate)
            .map_err(err)?;
        let old: Option<String> = tx
            .query_row(
                "SELECT body FROM journal WHERE source=?1 AND epoch=?2 AND seq=?3",
                params![e.source_id, sql(e.epoch)?, sql(e.seq)?],
                |r| r.get(0),
            )
            .optional()
            .map_err(err)?;
        if let Some(prior) = old {
            require(
                decode::<Event>(&prior)? == *e,
                "observation identity conflict",
            )?;
            return Ok(false);
        }
        tx.execute(
            "INSERT INTO journal(source,epoch,seq,kind,body) VALUES(?1,?2,?3,?4,?5)",
            params![e.source_id, sql(e.epoch)?, sql(e.seq)?, e.kind, body],
        )
        .map_err(err)?;
        tx.commit().map_err(err)?;
        Ok(true)
    }
    /// Last local status, including an unsent fault, by original acquisition UTC.
    pub fn local_status(&self) -> Result<Option<Event>> {
        let mut q = self
            .db
            .prepare(
                "SELECT body FROM journal WHERE kind='status' AND json_extract(body,'$.utc_s')=
             (SELECT max(json_extract(body,'$.utc_s')) FROM journal WHERE kind='status')",
            )
            .map_err(err)?;
        let group = q
            .query_map([], |r| r.get::<_, String>(0))
            .map_err(err)?
            .map(|row| decode::<Event>(&row.map_err(err)?))
            .collect::<Result<Vec<_>>>()?;
        Ok(admission::newest(group.iter())?.cloned())
    }
    /// Prefer the latest live status. Return a single stream, then oldest
    /// backlog, bounded independently of retained volume and link downtime.
    pub fn batch(&self, link: Link, limit: usize) -> Result<Vec<Event>> {
        self.batch_limited(link, limit, usize::MAX)
    }
    /// Return the highest eligible priority on this hull, excluding tasks
    /// that have not yet reached the edge. Commands are arbitrated first.
    pub fn demand(&self, now: u64) -> Result<radio::Priority> {
        self.priority_head(now, false).map(|(p, _)| p)
    }

    /// One complete, independently decodable radio message at most. Do not
    /// replace an urgent message with a cheaper old one on a busy channel.
    pub fn batch_shared(&self, now: u64, wire_budget: usize) -> Result<Vec<Event>> {
        self.shared(now, wire_budget, false)
    }
    pub fn shared(&self, now: u64, wire_budget: usize, paced: bool) -> Result<Vec<Event>> {
        if wire_budget == 0 {
            return Ok(vec![]);
        }
        let (rank, event) = self.priority_head(now, paced)?;
        let Some(event) = event.filter(|_| rank != radio::Priority::Idle) else {
            return Ok(vec![]);
        };
        let raw = radio::encoded(&event, Link::LoRa)?;
        if Link::LoRa.charge(raw.len()) > wire_budget {
            return Ok(vec![]);
        }
        radio::transfer(&raw)?;
        let decoded = radio::observed(&raw, Link::LoRa)?;
        require(decoded == event, "radio identity changed")?;
        Ok(vec![decoded])
    }
    /// Use the confirmed maximum, never the last replayed sample. Each
    /// query has the delivered,kind,epoch,seq index or the pending index.
    pub fn priority_head(&self, now: u64, paced: bool) -> Result<(radio::Priority, Option<Event>)> {
        let oldest:Option<Event>=self.db.query_row(
            "SELECT body FROM journal WHERE delivered=0 AND length(CAST(body AS BLOB))<=?1 ORDER BY epoch,seq,source LIMIT 1",
            [SMALL as i64],|row|row.get::<_,String>(0)
        ).optional().map_err(err)?.as_deref().map(decode).transpose()?;
        let Some(oldest) = oldest else {
            return Ok((radio::Priority::Idle, None));
        };
        let status = |delivered: bool| -> Result<Option<Event>> {
            self.db.query_row(
                "SELECT body FROM journal WHERE delivered=?1 AND kind='status'
                AND (?1 OR length(CAST(body AS BLOB))<=?2) ORDER BY epoch DESC,seq DESC,source DESC LIMIT 1",
                params![delivered,SMALL as i64],|row|row.get::<_,String>(0)
            ).optional().map_err(err)?.as_deref().map(decode).transpose()
        };
        let latest = status(false)?;
        let prior = status(true)?;
        let (rank, head) = radio::candidate(now, latest.as_ref(), &oldest, prior.as_ref(), paced);
        Ok((rank, Some(head.clone())))
    }
    /// Current small-message demand independent of the remaining window.
    /// A superseded safety warning cannot preempt every future rotation.
    pub fn gateway_demand(&self) -> Result<(bool, bool)> {
        let pending=self.db.prepare("SELECT 1 FROM journal WHERE delivered=0 AND length(CAST(body AS BLOB))<=?1 LIMIT 1").map_err(err)?.exists([SMALL as i64]).map_err(err)?;
        if !pending {
            return Ok((false, false));
        }
        let status = |delivered: bool| -> Result<Option<Event>> {
            self.db.query_row("SELECT body FROM journal WHERE delivered=?1 AND kind='status'
                AND (?1 OR length(CAST(body AS BLOB))<=?2) ORDER BY epoch DESC,seq DESC,source DESC LIMIT 1",
                params![delivered,SMALL as i64],|r|r.get::<_,String>(0))
                .optional().map_err(err)?.as_deref().map(decode).transpose()
        };
        let active = match status(false)? {
            Some(e) if radio::urgent(&e) => radio::urgent_change(&e, status(true)?.as_ref()),
            _ => false,
        };
        Ok((true, active))
    }
    /// Select a whole-record batch for the remaining virtual channel budget.
    /// No record is acknowledged here, including on successful reassembly.
    pub fn batch_limited(
        &self,
        link: Link,
        limit: usize,
        wire_budget: usize,
    ) -> Result<Vec<Event>> {
        self.select_batch(link, limit, wire_budget, false)
    }
    /// Shared-gateway simulation. Retain the same acquisition identity and
    /// limit on the original message, then charge the actual reassembled
    /// representation, including the header of each fragment.
    pub fn batch_compact(&self, limit: usize, wire_budget: usize) -> Result<Vec<Event>> {
        self.select_batch(Link::LoRa, limit, wire_budget, true)
    }
    fn select_batch(
        &self,
        link: Link,
        limit: usize,
        wire_budget: usize,
        compact: bool,
    ) -> Result<Vec<Event>> {
        if link == Link::Offline || limit == 0 || wire_budget == 0 {
            return Ok(vec![]);
        }
        let budget = if compact {
            super::SMALL
        } else {
            radio::payload_budget(link, wire_budget)
        };
        let record = |statement: &str| -> Result<Option<Event>> {
            self.db
                .query_row(statement, [budget as i64], |r| r.get::<_, String>(0))
                .optional()
                .map_err(err)?
                .as_deref()
                .map(decode)
                .transpose()
        };
        let Some(oldest) = record(
            "SELECT body FROM journal WHERE delivered=0 AND length(CAST(body AS BLOB))<=?1
            ORDER BY epoch,seq,source LIMIT 1",
        )?
        else {
            return Ok(vec![]);
        };
        let current=record("SELECT body FROM journal WHERE delivered=0 AND kind='status' AND length(CAST(body AS BLOB))<=?1
            ORDER BY epoch DESC,seq DESC,source DESC LIMIT 1")?;
        let previous = self
            .db
            .query_row(
                "SELECT body FROM journal WHERE id=(SELECT head FROM last_batch WHERE id=1)",
                [],
                |r| r.get::<_, String>(0),
            )
            .optional()
            .map_err(err)?
            .as_deref()
            .map(decode)
            .transpose()?;
        let confirmed = if let Some(e) = current.as_ref() {
            self.db
                .query_row(
                    "SELECT epoch,seq FROM priority WHERE source=?1",
                    [&e.source_id],
                    |r| Ok((r.get::<_, i64>(0)? as u64, r.get::<_, i64>(1)? as u64)),
                )
                .optional()
                .map_err(err)?
        } else {
            None
        };
        let first = radio::first(previous.as_ref(), current.as_ref(), &oldest, confirmed);
        // A batch must stay in one stream. A current packet in a new boot
        // can preempt stale history, but cannot drag newer gaps ahead of
        // the preceding boot's missing observations.
        let limit = if first.epoch == oldest.epoch && first.source_id == oldest.source_id {
            limit
        } else {
            1
        };
        let (source, epoch, seq) = (&first.source_id, sql(first.epoch)?, sql(first.seq)?);
        let mut q=self.db.prepare("SELECT body FROM journal WHERE delivered=0 AND source=?1 AND epoch=?2 AND length(CAST(body AS BLOB))<=?3
            ORDER BY (seq=?4) DESC, seq ASC LIMIT ?5").map_err(err)?;
        let mut out = vec![];
        let mut size = 0;
        let mut remaining = wire_budget;
        for row in q
            .query_map(
                params![source, epoch, budget as i64, seq, limit.min(100) as i64],
                |r| r.get::<_, String>(0),
            )
            .map_err(err)?
        {
            let body = row.map_err(err)?;
            let event: Event = decode(&body)?;
            let bytes = if compact {
                radio::encoded(&event, link)?
            } else {
                body.into_bytes()
            };
            let wire = link.charge(bytes.len());
            if size + bytes.len() > budget || wire > remaining {
                break;
            }
            remaining -= wire;
            size += bytes.len() + 1;
            if link == Link::LoRa {
                radio::transfer(&bytes)?;
            }
            if compact {
                let decoded = radio::observed(&bytes, link)?;
                require(decoded == event, "delivery changed observation")?;
                out.push(decoded);
            } else {
                out.push(event)
            }
        }
        Ok(out)
    }
    /// A successful HTTP transaction durably stored this exact event and
    /// the reported contiguous prefix. A lost reply must not call this method.
    /// Delivery flags never delete the immutable local acquisition journal.
    pub fn ack(&mut self, e: &Event, ack_seq: u64) -> Result<()> {
        let tx = self
            .db
            .transaction_with_behavior(TransactionBehavior::Immediate)
            .map_err(err)?;
        let (prior, count): (String, i64) = tx
            .query_row(
                "SELECT body,(SELECT count(*) FROM journal WHERE source=?1 AND epoch=?2 AND seq<=?4)
            FROM journal WHERE source=?1 AND epoch=?2 AND seq=?3",
                params![e.source_id, sql(e.epoch)?, sql(e.seq)?,sql(ack_seq)?],
                |r| Ok((r.get(0)?, r.get(1)?)),
            )
            .map_err(err)?;
        require(
            decode::<Event>(&prior)? == *e && sql(ack_seq)? == count,
            "invalid receipt",
        )?;
        tx.execute(
            "INSERT OR REPLACE INTO last_batch(id,head)
            SELECT 1,id FROM journal WHERE source=?1 AND epoch=?2 AND seq=?3 AND delivered=0",
            params![e.source_id, sql(e.epoch)?, sql(e.seq)?],
        )
        .map_err(err)?;
        // Retained or re-exported statuses cannot become 'current' again.
        // Update the per-source watermark and delivery flags atomically.
        tx.execute(
            "INSERT INTO priority(source,epoch,seq)
            SELECT source,epoch,seq FROM journal WHERE kind='status' AND source=?1
            AND epoch=?2 AND (seq<=?3 OR seq=?4) ORDER BY seq DESC LIMIT 1
            ON CONFLICT(source) DO UPDATE SET epoch=excluded.epoch,seq=excluded.seq
            WHERE (excluded.epoch,excluded.seq)>(priority.epoch,priority.seq)",
            params![e.source_id, sql(e.epoch)?, sql(ack_seq)?, sql(e.seq)?],
        )
        .map_err(err)?;
        tx.execute(
            "UPDATE journal SET delivered=1 WHERE delivered=0 AND source=?1 AND epoch=?2 AND (seq<=?3 OR seq=?4)",
            params![e.source_id, sql(e.epoch)?, sql(ack_seq)?, sql(e.seq)?],
        )
        .map_err(err)?;
        tx.commit().map_err(err)
    }
    /// Restore the most recent private service observation across a power
    /// loss, even after every packet has been delivered. A missing observation
    /// remains unknown. Opening the journal never starts a new deployment.
    /// Return the entire original event so observation age and identity cannot
    /// be mistaken for a new measurement or an onboard command.
    pub fn service_snapshot(&self, source: &str) -> Result<Option<Event>> {
        let latest: Option<String> = self
            .db
            .query_row(
                "SELECT body FROM journal WHERE source=?1 AND kind='status'
             AND json_type(body,'$.payload.service')='object'
             ORDER BY epoch DESC,seq DESC LIMIT 1",
                [source],
                |row| row.get(0),
            )
            .optional()
            .map_err(err)?;
        let Some(body) = latest else { return Ok(None) };
        let e: Event = decode(&body)?;
        e.validate()?;
        require(
            e.vessel_id == self.vessel && e.config_id == self.config && e.source_id == source,
            "service identity mismatch",
        )?;
        Ok(Some(e))
    }
    pub fn replay(&mut self, source: &str, epoch: u64, start: u64, end: u64) -> Result<usize> {
        require(
            start > 0 && end >= start && end - start < 10_000,
            "bad replay range",
        )?;
        self.db.execute("UPDATE journal SET delivered=0 WHERE source=?1 AND epoch=?2 AND seq BETWEEN ?3 AND ?4",params![source,sql(epoch)?,sql(start)?,sql(end)?]).map_err(err)
    }
    pub fn helm_fault(&mut self) -> Result<()> {
        self.update(|_, s| {
            s.helm_fault = true;
            s.safety_stop();
            Ok(())
        })
    }
}

fn control(s: &mut State, t: &Task, p: Permit) -> Result<()> {
    let m = &t.metadata;
    let mode = super::authorize_command(
        t,
        p,
        s.epoch,
        s.command_seq,
        s.helm_fault || s.aborted || s.trial.is_some(),
    )?;
    s.command_seq = num(m, "seq")?;
    s.qualified = false;
    let mut status = m.clone();
    status["task_id"] = json!(t.id);
    s.last_command = Some(status);
    s.last_command_utc = Some(t.issued_utc);
    s.command_expires_utc = Some(t.expires_utc);
    s.aborted |= m["command"] == "abort";
    s.mode = mode.into();
    Ok(())
}

fn stage(tx: &Transaction<'_>, s: &mut State, t: &Task) -> Result<Receipt> {
    let is_map = t.kind == "map";
    if is_map {
        s.mount(t)?
    } else {
        require(s.trial.is_none(), "cannot replace a trial")?;
        s.image(t)?;
        if let Some(prior) = &s.stage {
            require(
                num(&t.metadata, "version")? > num(&prior.metadata, "version")?,
                "staged image supersedes offer",
            )?;
        }
    }
    let slot = if is_map {
        &mut s.map_offer
    } else {
        &mut s.ota_offer
    };
    if let Some(prior) = slot
        && prior.signature != t.signature
    {
        require(t.id > prior.id, "conflicting or superseded release")?;
        tx.execute("DELETE FROM chunks WHERE task=?1", [sql(prior.id)?])
            .map_err(err)?;
    }
    *slot = Some(t.clone());
    Ok(Receipt::new(
        "received",
        "verified manifest, no activation",
        offset(tx, t)?,
    ))
}

fn trial(
    tx: &Transaction<'_>,
    s: &mut State,
    t: &Task,
    p: Permit,
    now: u64,
    keys: &Keys,
) -> Result<()> {
    let m = &t.metadata;
    require(
        s.trial.is_none()
            && p.activation_ready()
            && !s.aborted
            && !s.helm_fault
            && p.authority_epoch == s.epoch
            && num(m, "authority_epoch")? == s.epoch
            && num(m, "seq")? > s.activation_seq,
        "activation inhibited or obsolete",
    )?;
    let candidate = s.stage.as_ref().ok_or("no staged firmware")?;
    require(
        num(m, "target_id")? == candidate.id
            && t.sha256 == candidate.sha256
            && m["serial"] == s.vessel
            && m["campaign"] == candidate.metadata["campaign"],
        "wrong activation target",
    )?;
    candidate.verify(keys)?;
    s.image(candidate)?;
    read_all(tx, candidate)?;
    s.activation_seq = num(m, "seq")?;
    s.safety_stop();
    s.trial = Some(Trial {
        grant: t.clone(),
        start: now,
        deadline: now.checked_add(10).ok_or("bad trial time")?,
    });
    Ok(())
}

fn resolve(tx: &Transaction<'_>, s: &mut State, pass: bool) -> Result<Receipt> {
    let pending = s.trial.take().ok_or("no pending trial")?;
    let t = s.stage.take().ok_or("missing candidate")?;
    let good = pass && !s.aborted && !s.helm_fault && read_all(tx, &t).is_ok();
    let receipt = if good {
        s.running = json!({"version":t.metadata["version"],"slot":t.metadata["slot"],"sha256":t.sha256,"task_id":t.id});
        Receipt::new("applied", "local trial confirmed, motion inhibited", 0)
    } else {
        Receipt::new(
            "rollback",
            "failed or interrupted trial, confirmed baseline retained",
            0,
        )
    };
    s.boot()?;
    remember(tx, s, &pending.grant, receipt)
}

impl Edge {
    /// Accept an unexpired signed envelope, returning the retained result
    /// on an exact retry. An expired task fails even when the station can
    /// still accept a repeated receipt. A retry never causes reexecution.
    pub fn offer(&mut self, t: &Task, link: Link, now: u64, p: Permit) -> Result<Receipt> {
        if p.helm_fault {
            self.helm_fault()?
        }
        self.expire(now)?;
        self.update(|tx, s| {
            s.enrollment(t, link, now, &self.keys)?;
            if link == Link::LoRa {
                radio::transfer(encode(t)?.as_bytes())?;
            }
            if let Some(r) = result(tx, t)? {
                return Ok(r);
            }
            for active in [&s.map_offer, &s.ota_offer].into_iter().flatten() {
                require(
                    active.id != t.id || active.signature == t.signature,
                    "conflicting task identity",
                )?;
            }
            let m = &t.metadata;
            let receipt = match t.kind.as_str() {
                "map" | "ota" => return stage(tx, s, t),
                "level" => {
                    let map = s.map.as_ref().ok_or("no reviewed reach")?;
                    require(
                        super::same_base(text(m, "base_sha256")?, &map.sha256)
                            && m["reach_id"] == map.metadata["reach_id"]
                            && m["datum"] == map.metadata["datum"]
                            && now >= num(&map.metadata, "valid_from")?
                            && t.expires_utc <= num(&map.metadata, "valid_to")?
                            && now < t.expires_utc
                            && num(m, "utc_s")? >= num(&map.metadata, "valid_from")?
                            && s.level.as_ref().is_none_or(|prior| {
                                num(&prior.metadata, "utc_s").ok() < num(m, "utc_s").ok()
                            }),
                        "wrong base, period, datum or stale observation",
                    )?;
                    s.level = Some(t.clone());
                    Receipt::new(
                        "applied",
                        "level retained for review, no gauge transfer qualified",
                        0,
                    )
                }
                "command" => {
                    if !t.is_stop() {
                        t.verify_status_binding(
                            &self.local_status()?.ok_or("no local status")?,
                            now,
                        )?;
                    }
                    control(s, t, p)?;
                    Receipt::new(
                        "applied",
                        "command recorded, actuator response unconfirmed",
                        0,
                    )
                }
                "activate" => {
                    trial(tx, s, t, p, now, &self.keys)?;
                    Receipt::new("received", "trial pending independent confirmation", 0)
                }
                _ => return Err("unsupported task".into()),
            };
            remember(tx, s, t, receipt)
        })
    }
    /// Transfer one aligned range. Each verified checkpoint is committed
    /// atomically with its bytes. A caller cannot reclassify chunks as updates.
    pub fn chunk(
        &mut self,
        t: &Task,
        link: Link,
        now: u64,
        start: u64,
        data: &[u8],
        checksum: &str,
    ) -> Result<Receipt> {
        require(
            link.bulk()
                && start.is_multiple_of(CHUNK as u64)
                && data.len() <= CHUNK
                && sha256(data) == checksum,
            "path, alignment or chunk digest",
        )?;
        self.update(|tx, s| {
            s.enrollment(t, link, now, &self.keys)?;
            let size = num(&t.metadata, "bytes")?;
            require(
                start < size && data.len() as u64 == (size - start).min(CHUNK as u64),
                "invalid range",
            )?;
            if let Some(r) = result(tx, t)? {
                let stored: Vec<u8> = tx
                    .query_row(
                        "SELECT bytes FROM chunks WHERE task=?1 AND offset=?2",
                        params![sql(t.id)?, sql(start)?],
                        |r| r.get(0),
                    )
                    .map_err(err)?;
                require(stored == data, "conflicting complete chunk")?;
                return Ok(r);
            }
            let offer = match t.kind.as_str() {
                "map" => s.map_offer.as_ref(),
                "ota" => s.ota_offer.as_ref(),
                _ => None,
            };
            require(offer == Some(t), "missing or mismatched stage")?;
            let next = offset(tx, t)?;
            if start < next {
                let stored: Vec<u8> = tx
                    .query_row(
                        "SELECT bytes FROM chunks WHERE task=?1 AND offset=?2",
                        params![sql(t.id)?, sql(start)?],
                        |r| r.get(0),
                    )
                    .map_err(err)?;
                require(stored == data, "conflicting retry")?;
                return Ok(Receipt::new("received", "identical retry", next));
            }
            require(start == next, "chunk gap")?;
            tx.execute(
                "INSERT INTO chunks VALUES(?1,?2,?3)",
                params![sql(t.id)?, sql(start)?, data],
            )
            .map_err(err)?;
            let next = next + data.len() as u64;
            if next < size {
                return Ok(Receipt::new(
                    "received",
                    "durable contiguous checkpoint",
                    next,
                ));
            }
            let all = read_all(tx, t)?;
            let outcome = if t.kind == "map" {
                s.mount(t)?;
                verify_map(&all, t)?;
                require(
                    s.route_pin.is_none(),
                    "finish current passage before swapping charts",
                )?;
                s.max_revision = num(&t.metadata, "revision")?;
                s.previous_map = s.map.replace(t.clone());
                s.map_offer = None;
                s.level = None;
                s.safety_stop();
                Receipt::new(
                    "applied",
                    "chart installed offline, route re-admission required",
                    next,
                )
            } else {
                s.image(t)?;
                require(s.trial.is_none(), "active trial")?;
                s.stage = Some(t.clone());
                s.ota_offer = None;
                Receipt::new(
                    "staged",
                    "content verified, separate local activation required",
                    next,
                )
            };
            remember(tx, s, t, outcome)
        })
    }
    /// The bench supplies a single explicit attestation for all local checks.
    /// Use confirm_identity to test each predicate independently.
    pub fn confirm(&mut self, now: u64, healthy: bool) -> Result<Receipt> {
        let s = self.state()?;
        let t = s.stage.as_ref().ok_or("no stage")?;
        self.confirm_identity(now, t.id, &t.sha256, healthy, healthy)
    }
    pub fn confirm_identity(
        &mut self,
        now: u64,
        trial_id: u64,
        running_sha: &str,
        self_test: bool,
        service_restored: bool,
    ) -> Result<Receipt> {
        self.update(|tx, s| {
            let trial = s.trial.as_ref().ok_or("no trial")?;
            let passed = now >= trial.start
                && now < trial.deadline
                && self_test
                && service_restored
                && s.stage.as_ref().is_some_and(|t| {
                    t.id == trial_id && t.sha256 == running_sha && t.verify(&self.keys).is_ok()
                });
            resolve(tx, s, passed)
        })
    }
    fn expire(&self, now: u64) -> Result<()> {
        // A disconnected manual helm must not keep turning indefinitely.
        // A stale or ambiguous clock invalidates the setpoint permanently.
        let stale_manual = |s: &State| {
            s.mode == "manual"
                && (s.last_command_utc.is_none_or(|t| now < t)
                    || s.command_expires_utc.is_none_or(|t| now >= t))
        };
        if stale_manual(&self.state()?) {
            self.update(|_, s| {
                if stale_manual(s) {
                    s.safety_stop();
                }
                Ok(())
            })?;
        }
        if self
            .state()?
            .trial
            .as_ref()
            .is_some_and(|p| now >= p.deadline || now < p.start)
        {
            self.update(|tx, s| {
                if s.trial
                    .as_ref()
                    .is_some_and(|p| now >= p.deadline || now < p.start)
                {
                    resolve(tx, s, false)?;
                }
                Ok(())
            })?;
        }
        Ok(())
    }
    /// Explicit power loss. Roll back a trial and invalidate old authority.
    /// Recheck the saved map. A failed fallback cannot confer authority.
    pub fn restart(&mut self, _now: u64) -> Result<Option<Receipt>> {
        self.update(|tx, s| {
            let outcome = if s.trial.is_some() {
                Some(resolve(tx, s, false)?)
            } else {
                s.boot()?;
                None
            };
            let valid = |t: &Task| {
                t.verify(&self.keys).is_ok()
                    && read_all(tx, t).and_then(|v| verify_map(&v, t)).is_ok()
            };
            if s.map.as_ref().is_some_and(|m| !valid(m)) {
                s.map = s.previous_map.take().filter(valid);
                s.level = None;
            }
            Ok(outcome)
        })
    }
    /// Hold one immutable chart while a simulated reader is active.
    /// Releasing the reader never grants authority to navigate.
    pub fn mount_reader(&mut self, digest: Option<&str>) -> Result<()> {
        self.update(|_, s| {
            if let Some(d) = digest {
                require(
                    s.map.as_ref().is_some_and(|t| t.sha256 == d),
                    "chart missing",
                )?;
            }
            s.route_pin = digest.map(String::from);
            s.reader_generation = s
                .reader_generation
                .checked_add(1)
                .ok_or("reader generation exhausted")?;
            Ok(())
        })
    }
    /// Convert a validated bench observation to the existing VC1 input in
    /// metres. This does not qualify a transfer relationship or select policy.
    pub fn simulated_level(&self, now: u64) -> Result<Option<blue_sailing::geography::Level>> {
        let s = self.state()?;
        let (Some(t), Some(map)) = (s.level, s.map) else {
            return Ok(None);
        };
        let m = &t.metadata;
        if now < t.issued_utc || now >= t.expires_utc || m["base_sha256"] != map.sha256 {
            return Ok(None);
        }
        t.verify(&self.keys)?;
        let mm = m["level_mm"].as_i64().ok_or("lost observation")?
            + m["conversion_mm"].as_i64().ok_or("lost datum")?;
        Ok(Some(blue_sailing::geography::Level {
            reference: num(m, "datum")? as u32,
            reach: num(m, "reach_id")? as u32,
            observed: num(m, "utc_s")?,
            expires: t.expires_utc,
            stage: mm as f32 / 1000.,
            error: num(m, "uncertainty_mm")? as f32 / 1000.,
        }))
    }
    pub fn status(&self) -> Result<Value> {
        self.status_at(
            SystemTime::now()
                .duration_since(UNIX_EPOCH)
                .map_err(err)?
                .as_secs(),
        )
    }
    pub fn status_at(&self, now: u64) -> Result<Value> {
        self.expire(now)?;
        let s = self.state()?;
        let (retained, queued): (i64, i64) = self
            .db
            .query_row(
                "SELECT count(*),COALESCE(sum(1-delivered),0) FROM journal",
                [],
                |r| Ok((r.get(0)?, r.get(1)?)),
            )
            .map_err(err)?;
        let mut map = Value::Null;
        let mut eligible = false;
        if let Some(t) = &s.map {
            map = t.metadata.clone();
            map["sha256"] = json!(t.sha256);
            eligible = now >= num(&map, "valid_from")? && now < num(&map, "valid_to")?;
            map["eligible"] = json!(eligible);
        }
        Ok(
            json!({"vessel_id":s.vessel,"config_id":s.config,"boot_epoch":s.epoch,"queued":queued,"retained":retained,
            "aborted":s.aborted,"qualified":s.qualified,"helm_fault":s.helm_fault,"mode":s.mode,
            "last_command":s.last_command,"last_command_utc":s.last_command_utc,
            "command_expires_utc":s.command_expires_utc,"running":s.running,"trial":s.trial,"staged":s.stage,"map":map,
            "level":s.level.filter(|l|eligible && l.issued_utc<=now && l.expires_utc>now),
            "motion_permitted":false,"gauge_qualified":false,"last_outcome":s.last_outcome}),
        )
    }
}
