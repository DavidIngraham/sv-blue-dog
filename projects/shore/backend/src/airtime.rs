//! Per-vessel duplex link windows. Time advances only with the station clock.
use super::*;
use blue_edge::Link;
use blue_edge::radio::Gateway;

pub struct Window {
    link: Link,
    start: u64,
    limit: usize,
    used: usize,
    prior: usize,
    cumulative: i64,
    airtime: u64,
    enabled: bool,
    gateway: Option<(Gateway, usize)>,
}
impl Window {
    pub fn open(
        r: &Request,
        vessel: &str,
        link: Link,
        enabled: bool,
        demand: Option<blue_edge::radio::Priority>,
    ) -> Result<Self> {
        let (limit, seconds) = link.allowance();
        let (time, bytes, cumulative) =
            r.db.query_row(
                "SELECT start,used,total FROM budgets WHERE vessel=? AND link=?",
                params![vessel, format!("{link:?}")],
                |row| {
                    Ok((
                        row.get::<_, i64>(0)?,
                        row.get::<_, i64>(1)?,
                        row.get::<_, i64>(2)?,
                    ))
                },
            )
            .optional()?
            .unwrap_or((r.now, 0, 0));
        let (start, used) = if r.now >= time + seconds as i64 {
            (r.now as u64, 0)
        } else {
            (time as u64, bytes as usize)
        };
        let gateway = if let Some(priority) = demand {
            let serialized: Option<String> =
                r.db.query_row("SELECT state FROM demo_gateway WHERE id=1", [], |row| {
                    row.get(0)
                })
                .optional()?;
            let mut g: Gateway = serialized
                .as_deref()
                .map(serde_json::from_str)
                .transpose()
                .map_err(|_| internal())?
                .unwrap_or_default();
            let allowance = g.request(r.now as u64, vessel, priority);
            Some((g, allowance))
        } else {
            None
        };
        Ok(Self {
            link,
            start,
            limit,
            used,
            prior: used,
            cumulative,
            airtime: 0,
            enabled,
            gateway,
        })
    }
    pub fn remaining(&self) -> usize {
        if self.enabled || self.link == Link::Offline {
            let own = self.limit.saturating_sub(self.used);
            self.gateway.as_ref().map_or(own, |(_, limit)| {
                own.min(limit.saturating_sub(self.used - self.prior))
            })
        } else {
            usize::MAX
        }
    }
    pub fn reserve(&self, n: usize) -> usize {
        self.remaining().saturating_sub(self.link.charge(n))
    }
    pub fn send(&mut self, payload: usize, reply_reservation: usize) -> bool {
        let wire = self.link.charge(payload);
        if wire > self.reserve(reply_reservation) {
            return false;
        }
        self.used += wire;
        self.airtime += self.link.airtime_ms(payload);
        true
    }
    pub fn record(self, r: &Request, vessel: &str) -> Result<Value> {
        let sent = self.used - self.prior;
        let total = self.cumulative + sent as i64;
        let seconds = self.link.allowance().1;
        if self.enabled {
            r.db.execute("INSERT INTO budgets VALUES(?,?,?,?,?) ON CONFLICT(vessel,link) DO UPDATE SET start=excluded.start,used=excluded.used,total=excluded.total",params![vessel,format!("{:?}",self.link),self.start as i64,self.used as i64,total])?;
        }
        let mut report = json!({"enabled":self.enabled,"budget_bytes":self.limit,"remaining_bytes":self.limit.saturating_sub(self.used),"sent_bytes":sent,"total_bytes":total,"airtime_ms":self.airtime,"window_s":seconds,"retry_utc":self.start+seconds});
        if let Some((mut g, _)) = self.gateway {
            g.spend(r.now as u64, vessel, sent).map_err(bad)?;
            r.db.execute(
                "INSERT INTO demo_gateway VALUES(1,?) ON CONFLICT(id) DO UPDATE SET state=excluded.state",
                [serde_json::to_string(&g).map_err(|_|internal())?]
            )?;
            report["gateway"] = blue_station::gateway_status(&g);
        }
        Ok(report)
    }
}
pub fn bytes(v: &impl serde::Serialize) -> Result<usize> {
    Ok(serde_json::to_vec(v).map_err(|_| internal())?.len())
}
