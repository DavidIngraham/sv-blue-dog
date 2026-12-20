//! A read-only ledger of observations by reviewed site and vessel. These
//! counts neither grant collection credit nor certify a visit or a replicate.
use super::*;

struct Award {
    site: Reference,
    binding: Value,
    issued: u64,
}

#[derive(Default)]
struct Count {
    total: u64,
    credited: u64,
    attributed: u64,
}

type Row = (String, u64, Option<String>, String);

/// Consume each unique, delivered journal row once. No raw sensor data or
/// unassigned vessel records are retained in this accumulator.
#[derive(Default)]
pub struct Summary {
    now: u64,
    awards: BTreeMap<(String, u64), Award>,
    products: BTreeSet<String>,
    vessels: BTreeMap<String, Count>,
    rows: BTreeMap<Row, Count>,
    without_window: u64,
}

impl Station {
    /// Build the lookup using the session's authorized *applied* tasks.
    /// Receiving a proposal or a queued command is insufficient.
    pub fn summary(&self, ctx: &Context, q: &Value) -> Result<Summary> {
        require(
            q == &json!({"op":"summary"}) && !self.replaying(&ctx.session),
            "summary is live only",
        )?;
        let mut s = Summary {
            now: ctx.now,
            ..Summary::default()
        };
        let mut accepted = BTreeMap::new();
        for (id, v) in &ctx.vessels {
            s.vessels.insert(id.clone(), Count::default());
            for task in &v.tasks {
                if task["state"] == "applied"
                    && task["vessel_id"] == *id
                    && let (Some(n), Some(issued)) =
                        (task["id"].as_u64(), task["issued_utc"].as_u64())
                {
                    accepted.insert((id.clone(), n), issued);
                }
            }
        }
        for r in self.reviews.values() {
            if r.completed.is_none() || !ctx.owns(&r.intent.targets) {
                continue;
            }
            let Some(site) = self.library.single_site(ctx, &r.intent.refs) else {
                continue;
            };
            for d in &r.results {
                if let (Some(n), Some(b)) = (d.task_id, &d.binding) {
                    let key = (d.vessel_id.clone(), n);
                    if let Some(&issued) = accepted.get(&key) {
                        s.awards.insert(
                            key,
                            Award {
                                site: site.clone(),
                                binding: b.clone(),
                                issued,
                            },
                        );
                    }
                }
            }
        }
        Ok(s)
    }
}

impl Summary {
    /// Credit is the existing review decision, independent of publication.
    /// The native unique constraint and demo journal enforce stream deduplication.
    pub fn observe(&mut self, e: &Event, credited: bool) {
        if e.kind != "science" || e.utc_s > self.now {
            return;
        }
        let Some(v) = self.vessels.get_mut(&e.vessel_id) else {
            return;
        };
        let p = &e.payload;
        v.total += 1;
        v.credited += u64::from(credited);
        if !p["window_id"].as_str().is_some_and(valid_id) {
            self.without_window += 1;
        }
        let product = p["product_id"]
            .as_str()
            .filter(|x| valid_id(x))
            .map(str::to_owned);
        if let Some(name) = &product {
            self.products.insert(name.clone());
        }
        let Some(a) = p["task_id"]
            .as_u64()
            .and_then(|id| self.awards.get(&(e.vessel_id.clone(), id)))
        else {
            return;
        };
        let b = &a.binding;
        if e.utc_s < a.issued
            || b["config_id"] != e.config_id
            || b["clock_id"] != e.clock_id
            || b["source_id"] != e.source_id
            || b["epoch"] != e.epoch
            || b["authority_epoch"] != p["boot_epoch"]
            || p["boot_epoch"].as_u64().is_none()
        {
            return;
        }
        v.attributed += 1;
        let row = self
            .rows
            .entry((a.site.id.clone(), a.site.rev, product, e.vessel_id.clone()))
            .or_default();
        row.total += 1;
        row.credited += u64::from(credited);
    }

    pub fn view(&self) -> Value {
        let mut all = Count::default();
        let vessels:Vec<_>=self.vessels.iter().map(|(id,c)| {
            all.total+=c.total;
            all.credited+=c.credited;
            all.attributed+=c.attributed;
            json!({"vessel_id":id,"total":c.total,"attributed":c.attributed,"credited_records":c.credited})
        }).collect();
        let mut distinct = BTreeSet::new();
        let sites:Vec<_>=self.rows.iter().map(|((id,rev,product,v),c)| {
            distinct.insert(id);
            json!({"id":id,"rev":rev,"product_id":product,"vessel_id":v,"total":c.total,"credited_records":c.credited})
        }).collect();
        json!({"total":all.total,"attributed":all.attributed,"unattributed":all.total-all.attributed,
            "distinct_sites":distinct.len(),"distinct_products":self.products.len(),"without_window":self.without_window,
            "credited_records":all.credited,"vessels":vessels,"sites":sites})
    }
}
