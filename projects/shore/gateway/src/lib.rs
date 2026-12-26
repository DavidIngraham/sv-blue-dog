//! Local SC-01 vessel edge. Host simulation only. No board, socket or radio access.
//! Every transport carries the same record identity and the same signed task.
//! Credentials belong to the API wrapper. Never pass signing secrets to Edge.

use ed25519_dalek::{Signature, Signer, SigningKey, VerifyingKey};
use serde::{Deserialize, Serialize};
use serde_json::{Value, json};
use sha2::{Digest, Sha256};
use std::fmt::Write;
pub mod admission;
#[cfg(feature = "sqlite")]
mod journal;
mod pose;
pub mod radio;
pub mod service;
#[cfg(feature = "sqlite")]
pub use journal::{Edge, InstalledRegion};

type Result<T> = std::result::Result<T, String>;
pub const CHUNK: usize = 16384;
pub const MAX_ARTIFACT: u64 = 16 * 1024 * 1024;
pub const SMALL: usize = 1024;
pub const FACTORY: &str = "SC-01 simulation factory image v1";

/// Acquisition identity stays immutable across path changes and retries.
#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Event {
    pub vessel_id: String,
    pub source_id: String,
    pub config_id: String,
    pub clock_id: String,
    pub epoch: u64,
    pub seq: u64,
    pub utc_s: u64,
    pub kind: String,
    pub schema: String,
    pub payload: Value,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
pub enum Link {
    #[serde(rename = "LTE")]
    Lte,
    LoRa,
    Dock,
    Offline,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
pub struct LinkHealth {
    cat_m: bool,
    gateway: bool,
    recovering: bool,
    disrupted: bool,
}
impl LinkHealth {
    pub fn resolve(&self) -> Result<Link> {
        require(
            !self.recovering || self.cat_m,
            "invalid modem recovery observation",
        )?;
        Ok(if self.disrupted {
            Link::Offline
        } else {
            Link::choose(false, self.cat_m && !self.recovering, self.gateway)
        })
    }
}

impl Link {
    /// Local dock operation does not depend on a cloud connection.
    pub fn choose(dock: bool, cat_m: bool, gateway: bool) -> Self {
        if dock {
            Self::Dock
        } else if cat_m {
            Self::Lte
        } else if gateway {
            Self::LoRa
        } else {
            Self::Offline
        }
    }
    /// Serialized bytes per window and duration in seconds. These rates
    /// are unqualified simulator settings, independent of signed policy.
    pub fn allowance(self) -> (usize, u64) {
        match self {
            Self::Offline => (0, 1),
            Self::LoRa => (1536, 5),
            Self::Lte => (40_000, 1),
            Self::Dock => (262_144, 1),
        }
    }

    /// Byte charge for a single message. LoRa frames carry the complete
    /// 36-byte reassembly header on every fragment, including the final one.
    /// Oversize and offline sends are ineligible at any finite budget.
    pub fn charge(self, payload: usize) -> usize {
        match self {
            Self::Offline => usize::MAX,
            Self::LoRa if payload > SMALL => usize::MAX,
            Self::LoRa => radio::wire_len(payload),
            _ => payload,
        }
    }

    /// Optimistic transmission time only. Clients add latency, queueing,
    /// random loss, contention and retry delay. No radio qualification.
    pub fn airtime_ms(self, payload: usize) -> u64 {
        match self {
            Self::Offline => u64::MAX,
            Self::LoRa => radio::airtime_ms(payload),
            _ => (payload as u64)
                .saturating_mul(1000)
                .div_ceil(self.allowance().0 as u64),
        }
    }

    pub fn bulk(self) -> bool {
        matches!(self, Self::Lte | Self::Dock)
    }
    /// Eligibility depends on the whole task, never on a proposed chunk.
    pub fn carries(self, kind: &str) -> bool {
        match kind {
            "level" | "command" => self.bulk() || self == Self::LoRa,
            "map" | "ota" | "activate" => self.bulk(),
            _ => false,
        }
    }
}

/// Map and image length is the complete binary. A small update is measured
/// as the entire signed envelope in bytes before fragmentation.
pub fn transfer_size(kind: &str, n: u64) -> Result<()> {
    let max = match kind {
        "level" | "command" => SMALL as u64,
        "map" | "ota" => MAX_ARTIFACT,
        _ => return Err("unsupported transfer type".into()),
    };
    require(
        (1..=max).contains(&n),
        if max == MAX_ARTIFACT {
            "package too large or empty"
        } else {
            "small message limit"
        },
    )
}
pub fn next_chart(proposal: u64, active: u64) -> bool {
    proposal > active && proposal <= u32::MAX as u64
}
pub fn level_observation(utc: u64, issued: u64) -> bool {
    utc > 0 && utc <= issued
}
pub fn same_base(base: &str, active: &str) -> bool {
    unhex::<32>(base).is_ok() && base == active
}

#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Task {
    pub id: u64,
    pub kind: String,
    pub vessel_id: String,
    pub issued_utc: u64,
    pub expires_utc: u64,
    pub sha256: String,
    pub metadata: Value,
    pub signature: String,
}

#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct Receipt {
    pub state: String,
    pub detail: String,
    pub next_byte: u64,
}

#[derive(Clone, Copy)]
pub struct Keys {
    pub release: [u8; 32],
    pub activation: [u8; 32],
    pub command: [u8; 32],
}

/// Current *local* observations, never authority transferred by a task.
/// Mirrors BlueDogScienceUpdates::PermitActivation. Unknown means false.
#[derive(Clone, Copy, Debug, Default)]
pub struct Permit {
    pub authority_epoch: u64,
    /// Positive evidence from local navigation admission. Does not select
    /// a firmware slot or attest that interrupting service is safe.
    pub motion_ready: bool,
    pub inventory_complete: bool,
    pub compatible: bool,
    pub sole_owner: bool,
    pub safe_to_interrupt: bool,
    pub power_qualified: bool,
    pub reserve_protected: bool,
    pub local_recovery_ready: bool,
    pub dependencies_available: bool,
    pub helm_fault: bool,
}

impl Permit {
    /// Explicit synthetic fixture. Authentication, content and fresh grant
    /// must still be verified independently, including after reconnect.
    pub fn bench(epoch: u64) -> Self {
        Self {
            authority_epoch: epoch,
            motion_ready: true,
            inventory_complete: true,
            compatible: true,
            sole_owner: true,
            safe_to_interrupt: true,
            power_qualified: true,
            reserve_protected: true,
            local_recovery_ready: true,
            dependencies_available: true,
            helm_fault: false,
        }
    }
    #[cfg(feature = "sqlite")]
    fn activation_ready(self) -> bool {
        self.inventory_complete
            && self.compatible
            && self.sole_owner
            && self.safe_to_interrupt
            && self.power_qualified
            && self.reserve_protected
            && self.local_recovery_ready
            && self.dependencies_available
            && !self.helm_fault
    }

    fn movement_ready(self) -> bool {
        self.motion_ready
            && self.inventory_complete
            && self.compatible
            && self.power_qualified
            && self.reserve_protected
            && self.local_recovery_ready
            && self.dependencies_available
            && !self.helm_fault
    }
}

/// Independent of host storage, require sole authority and an unconsumed
/// sequence even for a stop. Every movement also needs a local safe state.
pub fn authorize_command(
    t: &Task,
    p: Permit,
    epoch: u64,
    previous: u64,
    inhibited: bool,
) -> Result<&str> {
    let m = &t.metadata;
    require(
        t.kind == "command"
            && p.sole_owner
            && p.authority_epoch == epoch
            && num(m, "authority_epoch")? == epoch
            && num(m, "seq")? > previous,
        "unowned, wrong epoch or replayed command",
    )?;
    let action = text(m, "command")?;
    require(
        t.is_stop() || (p.movement_ready() && !inhibited),
        "steering inhibited",
    )?;
    Ok(match action {
        "abort" => "hold",
        "mode" => text(&m["args"], "mode")?,
        "heading" | "steer" => "manual",
        "loiter" => "loiter",
        "objective" => "objective",
        _ => return Err("unknown command".into()),
    })
}

fn require(ok: bool, message: &str) -> Result<()> {
    if ok { Ok(()) } else { Err(message.to_string()) }
}

fn hex(data: &[u8]) -> String {
    data.iter()
        .fold(String::with_capacity(data.len() * 2), |mut s, b| {
            write!(&mut s, "{b:02x}").unwrap();
            s
        })
}

pub fn sha256(data: &[u8]) -> String {
    hex(&Sha256::digest(data))
}

fn unhex<const N: usize>(s: &str) -> Result<[u8; N]> {
    require(
        s.len() == 2 * N
            && s.bytes()
                .all(|b| b.is_ascii_hexdigit() && !b.is_ascii_uppercase()),
        "invalid hex",
    )?;
    let mut result = [0; N];
    for (n, b) in result.iter_mut().enumerate() {
        *b = u8::from_str_radix(&s[2 * n..2 * n + 2], 16).map_err(|e| e.to_string())?;
    }
    Ok(result)
}

fn num(value: &Value, key: &str) -> Result<u64> {
    value[key]
        .as_u64()
        .filter(|n| *n <= i64::MAX as u64)
        .ok_or_else(|| format!("missing or invalid {key}"))
}
fn text<'a>(value: &'a Value, key: &str) -> Result<&'a str> {
    value[key]
        .as_str()
        .filter(|s| valid_id(s))
        .ok_or_else(|| format!("missing or invalid {key}"))
}
fn valid_id(s: &str) -> bool {
    !s.is_empty() && s.len() <= 128 && !s.chars().any(char::is_control) && s.trim() == s
}
fn exact(value: &Value, labels: &str) -> Result<()> {
    let obj = value.as_object().ok_or("object required")?;
    require(
        obj.len() == labels.split_whitespace().count()
            && labels.split_whitespace().all(|k| obj.contains_key(k)),
        "missing or unknown field",
    )
}

/// Stable identity of the status used to review a movement. New position
/// samples can arrive during a review, but neither a new chart nor a new
/// controller instance inherits its authorization. Unknown optional fields
/// stay null on thin links. The acquisition timestamp is tested separately.
pub fn status_binding(e: &Event, last_seq: u64) -> Value {
    let p = &e.payload;
    json!({"config_id":e.config_id, "authority_epoch":p["boot_epoch"],
        "clock_id":e.clock_id, "epoch":e.epoch, "source_id":e.source_id,
        "chart_revision":p["chart_revision"],"chart_sha256":p["chart_sha256"],
        "level_digest":p["level_digest"], "last_seq":last_seq})
}

pub fn binding_digest(binding: &Value) -> String {
    let mut canonical = binding.clone();
    canonical.sort_all_objects();
    sha256(canonical.to_string().as_bytes())
}

impl Task {
    /// Compare a fleet command with local observations only. Callers must
    /// also check signature, time, enrollment, sequence and local safety.
    /// A newly queued movement cannot use the legacy unbound envelope.
    pub fn verify_status_binding(&self, e: &Event, now: u64) -> Result<()> {
        require(
            self.kind == "command"
                && !self.is_stop()
                && self.vessel_id == e.vessel_id
                && e.kind == "status"
                && e.schema == "blue.status.v1"
                && self.metadata["config_id"] == e.config_id
                && self.metadata["authority_epoch"] == e.payload["boot_epoch"],
            "wrong local control identity",
        )?;
        let prior = num(&self.metadata, "seq")?
            .checked_sub(1)
            .ok_or("invalid command sequence")?;
        let action = if self.metadata["command"] == "mode" {
            &self.metadata["args"]["mode"]
        } else {
            &self.metadata["command"]
        };
        admission::check_status(
            now,
            &self.vessel_id,
            e,
            action.as_str().ok_or("missing action")?,
        )?;
        admission::check_mission_deadline(now, e, &self.metadata["args"])?;
        let expected = binding_digest(&status_binding(e, prior));
        require(
            self.metadata["status_binding_sha256"] == expected,
            "recipient, boot or chart changed",
        )
    }
    /// A stop bypasses the navigation check only. Ownership, authentication,
    /// expiry, configuration, boot and monotonic command order still apply.
    pub fn is_stop(&self) -> bool {
        self.kind == "command"
            && (self.metadata["command"] == "abort"
                || (self.metadata["command"] == "mode" && self.metadata["args"]["mode"] == "hold"))
    }
    /// A stop can bypass an outstanding guidance preview, never ownership,
    /// authentication, the physical link budget or a latched inhibition.
    pub fn command_priority(&self) -> radio::Priority {
        if self.is_stop() {
            if self.metadata["command"] == "abort" {
                radio::Priority::Abort
            } else {
                radio::Priority::Hold
            }
        } else if self.kind == "command" {
            radio::Priority::Urgent
        } else {
            radio::Priority::Idle
        }
    }

    /// Station-only cancellation, distinct from a vessel receipt. The
    /// caller checks that the earlier task is still outstanding. Neither
    /// an old-boot task nor a latent preview can be resumed on reconnect.
    pub fn supersedes(&self, prior: &Task) -> bool {
        self.is_stop()
            && prior.kind == "command"
            && prior.vessel_id == self.vessel_id
            && prior.id < self.id
            && (self.metadata["authority_epoch"] != prior.metadata["authority_epoch"]
                || self.metadata["config_id"] != prior.metadata["config_id"]
                || self.command_priority() >= prior.command_priority())
    }
    fn role(&self) -> Result<&'static str> {
        match self.kind.as_str() {
            "command" => Ok("command"),
            "activate" => Ok("activation"),
            "ota" | "level" | "map" => Ok("release"),
            _ => Err("unknown task".into()),
        }
    }
    /// Serialize a typed, canonical JSON tree with a protocol and key domain.
    /// Input wire order and arbitrary transport headers cannot grant authority.
    fn message(&self) -> Result<Vec<u8>> {
        let mut body = json!({"v":1,"role":self.role()?,"id":self.id,"kind":self.kind,"vessel_id":self.vessel_id,
            "issued_utc":self.issued_utc,"expires_utc":self.expires_utc,"sha256":self.sha256,"metadata":self.metadata});
        body.sort_all_objects();
        serde_json::to_vec(&body).map_err(|e| e.to_string())
    }
    /// Validate offer shape before release and again before acceptance.
    pub fn validate(&self) -> Result<()> {
        require(
            self.id > 0
                && self.id <= i64::MAX as u64
                && valid_id(&self.vessel_id)
                && self.issued_utc > 0
                && self.expires_utc > self.issued_utc
                && self.expires_utc <= i64::MAX as u64,
            "bad task identity or time",
        )?;
        let m = &self.metadata;
        text(m, "config_id")?;
        if matches!(self.kind.as_str(), "command" | "activate") {
            require(
                num(m, "authority_epoch")? > 0
                    && num(m, "seq")? > 0
                    && self.expires_utc - self.issued_utc <= 30,
                "invalid grant lifetime or epoch",
            )?;
        }
        if matches!(self.kind.as_str(), "ota" | "map") {
            transfer_size(&self.kind, num(m, "bytes")?)?;
        }
        if matches!(self.kind.as_str(), "command" | "level") {
            require(self.sha256.is_empty(), "unexpected artifact")?;
        } else {
            unhex::<32>(&self.sha256)?;
        }
        match self.kind.as_str() {
            "command" => {
                if m.get("status_binding_sha256").is_some() {
                    require(!self.is_stop(), "unexpected stop binding")?;
                    exact(
                        m,
                        "config_id authority_epoch seq command args status_binding_sha256",
                    )?;
                    unhex::<32>(text(m, "status_binding_sha256")?)?;
                } else {
                    exact(m, "config_id authority_epoch seq command args")?;
                }
                let a = &m["args"];
                match text(m, "command")? {
                    "abort" => exact(a, "")?,
                    "mode" => {
                        exact(a, "mode")?;
                        require(
                            matches!(text(a, "mode")?, "hold" | "return" | "manual" | "survey"),
                            "unknown mode",
                        )?;
                    }
                    "steer" => {
                        exact(a, "rudder_rad")?;
                        require(
                            a["rudder_rad"].as_f64().is_some_and(|x| x.abs() <= 0.52),
                            "invalid rudder",
                        )?;
                    }
                    "heading" => {
                        exact(a, "heading_deg")?;
                        require(
                            a["heading_deg"]
                                .as_f64()
                                .is_some_and(|x| (0.0..360.).contains(&x)),
                            "invalid heading",
                        )?;
                    }
                    "objective" | "loiter" => {
                        let deadline = a.get("mission_deadline_utc").is_some();
                        if deadline {
                            require(
                                (self.issued_utc.saturating_add(1)..=9_007_199_254_740_991)
                                    .contains(&num(a, "mission_deadline_utc")?),
                                "invalid mission deadline",
                            )?;
                        }
                        if m["command"] == "loiter" {
                            exact(
                                a,
                                if deadline {
                                    "lat_deg lon_deg radius_m dwell_s mission_deadline_utc"
                                } else {
                                    "lat_deg lon_deg radius_m dwell_s"
                                },
                            )?;
                            require(
                                a["radius_m"]
                                    .as_f64()
                                    .is_some_and(|x| (20.0..=250.).contains(&x))
                                    && (5..=3600).contains(&num(a, "dwell_s")?),
                                "invalid loiter radius or dwell",
                            )?;
                        } else {
                            exact(
                                a,
                                if deadline {
                                    "lat_deg lon_deg mission_deadline_utc"
                                } else {
                                    "lat_deg lon_deg"
                                },
                            )?;
                        }
                        require(
                            a["lat_deg"].as_f64().is_some_and(|x| x.abs() <= 90.)
                                && a["lon_deg"].as_f64().is_some_and(|x| x.abs() <= 180.),
                            "invalid coordinates",
                        )?;
                    }
                    _ => return Err("unknown command".into()),
                }
            }
            "level" => {
                exact(
                    m,
                    "config_id base_sha256 reach_id datum station agency utc_s level_mm conversion_mm uncertainty_mm",
                )?;
                unhex::<32>(text(m, "base_sha256")?)?;
                text(m, "station")?;
                require(
                    matches!(text(m, "agency")?, "USGS" | "USACE")
                        && num(m, "reach_id")? > 0
                        && num(m, "datum")? > 0
                        && level_observation(num(m, "utc_s")?, self.issued_utc)
                        && num(m, "uncertainty_mm")? <= i32::MAX as u64
                        && ["level_mm", "conversion_mm"]
                            .iter()
                            .all(|k| m[k].as_i64().is_some_and(|n| i32::try_from(n).is_ok())),
                    "unusable level",
                )?;
            }
            "activate" => {
                exact(m, "config_id authority_epoch seq serial campaign target_id")?;
                text(m, "serial")?;
                text(m, "campaign")?;
                require(num(m, "target_id")? > 0, "missing stage")?;
            }
            "map" => {
                exact(
                    m,
                    "config_id revision reach_id datum valid_from valid_to source_sha256 crc32 bytes",
                )?;
                unhex::<32>(text(m, "source_sha256")?)?;
                require(
                    ["reach_id", "datum", "revision"]
                        .iter()
                        .all(|k| num(m, k).is_ok_and(|n| (1..=u32::MAX as u64).contains(&n)))
                        && num(m, "crc32")? <= u32::MAX as u64
                        && num(m, "valid_from")? < num(m, "valid_to")?,
                    "invalid chart",
                )?;
            }
            "ota" => {
                exact(
                    m,
                    "config_id serial hardware baseline_sha256 version model release campaign dependency_sha256 recovery_sha256 bytes slot",
                )?;
                for k in ["serial", "hardware", "model", "release", "campaign"] {
                    text(m, k)?;
                }
                for k in ["baseline_sha256", "dependency_sha256", "recovery_sha256"] {
                    unhex::<32>(text(m, k)?)?;
                }
                require(
                    num(m, "version")? > 0 && num(m, "slot")? <= 1,
                    "bad slot or version",
                )?;
            }
            _ => return Err("unknown task".into()),
        }
        if matches!(self.kind.as_str(), "level" | "command") {
            let mut wire = self.clone();
            wire.signature = "0".repeat(128);
            transfer_size(
                &self.kind,
                serde_json::to_vec(&wire).map_err(|e| e.to_string())?.len() as u64,
            )?;
        }
        Ok(())
    }
    pub fn verify(&self, keys: &Keys) -> Result<()> {
        self.validate()?;
        let public = match self.role()? {
            "command" => keys.command,
            "activation" => keys.activation,
            _ => keys.release,
        };
        VerifyingKey::from_bytes(&public)
            .map_err(|_| "invalid public key")?
            .verify_strict(
                &self.message()?,
                &Signature::from_bytes(&unhex::<64>(&self.signature)?),
            )
            .map_err(|_| "signature rejected".into())
    }
}

pub fn public_key(secret: &[u8; 32]) -> [u8; 32] {
    SigningKey::from_bytes(secret).verifying_key().to_bytes()
}
/// Station only. The caller supplies the key for the authorized role.
pub fn sign(t: &mut Task, secret: &[u8; 32]) -> Result<()> {
    t.validate()?;
    t.signature = hex(&SigningKey::from_bytes(secret)
        .sign(&t.message()?)
        .to_bytes());
    Ok(())
}

/// Validate the pinned trial reach using the actual no_std vessel reader.
/// Source provenance comes from the reviewed manifest, never the upload.
/// A new reach needs a new separately reviewed binding before installation.
pub fn inspect_bd02(data: &[u8]) -> Result<Value> {
    use blue_sailing::{
        columbia,
        region::{Approval, Header, Slice},
    };
    let pin = Approval {
        sha256: columbia::SHA256,
        crc32: columbia::CRC32,
        revision: columbia::REVISION,
    };
    let h = Header::open(&Slice(data), pin).map_err(|e| format!("BD02 {e:?}"))?;
    let manifest: Value = serde_json::from_str(include_str!(
        "../../../../evidence/course/hood-lyle/columbia.json"
    ))
    .map_err(|e| e.to_string())?;
    require(
        manifest["sha256"] == hex(&pin.sha256)
            && manifest["crc32"] == pin.crc32
            && manifest["revision"] == h.revision
            && manifest["reach"] == h.reach
            && manifest["reference"] == h.reference
            && manifest["valid_from"] == h.valid_from
            && manifest["valid_to"] == h.valid_to
            && manifest["bytes"] == data.len(),
        "reach manifest mismatch",
    )?;
    Ok(
        json!({"reach_id":h.reach,"revision":h.revision,"datum":h.reference,"valid_from":h.valid_from,"valid_to":h.valid_to,
        "crc32":pin.crc32,"bytes":data.len(),"source_sha256":manifest["sourceSha256"]}),
    )
}

/// A separately provisioned local pin is required for a new generation.
/// Confirm the entire package, exact reference frame and every tile against
/// the same no_std reader VC1 uses. A browser-supplied file cannot mint a pin.
pub fn inspect_candidate(data: &[u8], reviewed: &Value) -> Result<Value> {
    use blue_sailing::{
        columbia,
        region::{Approval, Cache, Header, Slice},
    };
    exact(
        reviewed,
        "sha256 reach_id datum revision valid_from valid_to source_sha256 crc32 bytes",
    )?;
    let manifest: Value = serde_json::from_str(include_str!(
        "../../../../evidence/course/hood-lyle/columbia.json"
    ))
    .map_err(|e| e.to_string())?;
    let src = Slice(data);
    let pin = Approval {
        sha256: unhex::<32>(text(reviewed, "sha256")?)?,
        crc32: num(reviewed, "crc32")?
            .try_into()
            .map_err(|_| "invalid CRC")?,
        revision: num(reviewed, "revision")?
            .try_into()
            .map_err(|_| "invalid revision")?,
    };
    require(
        pin.revision > columbia::REVISION
            && data.len() <= MAX_ARTIFACT as usize
            && reviewed["bytes"] == data.len(),
        "revision or size refused",
    )?;
    unhex::<32>(text(reviewed, "source_sha256")?)?;
    let h = Header::open(&src, pin).map_err(|e| format!("candidate BD02 {e:?}"))?;
    require(
        h.reach == num(&manifest, "reach")? as u32
            && h.reference == num(&manifest, "reference")? as u32
            && reviewed["reach_id"] == h.reach
            && reviewed["datum"] == h.reference
            && reviewed["valid_from"] == h.valid_from
            && reviewed["valid_to"] == h.valid_to
            && manifest["lower"] == json!([h.west, h.south])
            && manifest["tileShape"] == json!([h.nx, h.ny])
            && manifest["origin"] == json!([h.lon_e7 as f64 / 1e7, h.lat_e7 as f64 / 1e7]),
        "wrong chart frame, reach or period",
    )?;
    let mut cache = Cache::new(h);
    for y in 0..h.ny {
        for x in 0..h.nx {
            cache
                .depth(
                    &src,
                    [
                        h.west as f32 + f32::from(x) * 64. + 1.,
                        h.south as f32 + f32::from(y) * 64. + 1.,
                    ],
                )
                .map_err(|e| format!("tile ({x},{y}) {e:?}"))?;
        }
    }
    let mut fields = reviewed.clone();
    fields.as_object_mut().unwrap().remove("sha256");
    Ok(fields)
}

#[cfg(feature = "sqlite")]
fn verify_map(bytes: &[u8], task: &Task) -> Result<()> {
    let mut pin = task.metadata.clone();
    pin.as_object_mut()
        .ok_or("missing map metadata")?
        .remove("config_id");
    let fields = if pin["revision"] == blue_sailing::columbia::REVISION {
        inspect_bd02(bytes)?
    } else {
        let mut reviewed = pin.clone();
        reviewed["sha256"] = json!(task.sha256);
        inspect_candidate(bytes, &reviewed)?
    };
    require(fields == pin, "approved metadata differs from map")
}
