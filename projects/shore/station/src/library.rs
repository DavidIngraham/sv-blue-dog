//! Shared planning objects. A revision does not grant navigation authority.
use super::*;

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
pub struct Reference {
    pub id: String,
    pub rev: u64,
}
#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
struct Edit {
    id: String,
    base: u64,
    kind: String,
    name: String,
    #[serde(default)]
    points: Vec<[f64; 2]>,
    #[serde(default)]
    radius_m: Option<f64>,
    #[serde(default)]
    refs: Vec<Reference>,
    #[serde(default)]
    archived: bool,
    #[serde(default)]
    scope: Option<Vec<String>>,
}
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct Revision {
    id: String,
    rev: u64,
    at: u64,
    actor: String,
    kind: String,
    name: String,
    points: Vec<[f64; 2]>,
    radius_m: Option<f64>,
    refs: Vec<Reference>,
    archived: bool,
    scope: Vec<String>,
}
#[derive(Debug, Default, Clone, Serialize, Deserialize)]
pub(super) struct Library(BTreeMap<String, Vec<Revision>>);

impl Library {
    /// Resolve the actual historical revisions, even after a later edit or
    /// retirement. A mission cannot nest another mission. Ambiguity, absence
    /// or a change in the operator's scope leaves the observation unassigned.
    pub fn single_site(&self, ctx: &Context, refs: &[Reference]) -> Option<Reference> {
        let mut site = None;
        let mut pending: Vec<_> = refs.iter().map(|r| (r, false)).collect();
        while let Some((r, nested)) = pending.pop() {
            let obj = self.0.get(&r.id)?.iter().find(|obj| obj.rev == r.rev)?;
            if obj.archived || !ctx.owns(&obj.scope) || obj.at > ctx.now {
                return None;
            }
            match obj.kind.as_str() {
                "mission" if nested => return None,
                "mission" => pending.extend(obj.refs.iter().map(|r| (r, true))),
                "site" if site.as_ref().is_some_and(|old| old != r) => return None,
                "site" => site = Some(r.clone()),
                _ => {}
            }
        }
        site
    }
    pub fn enumerate(&self, ctx: &Context, at: u64) -> (Vec<&Revision>, Vec<&Revision>) {
        let mut latest = vec![];
        let mut history = vec![];
        for rows in self.0.values() {
            let visible = rows.iter().filter(|r| r.at <= at && ctx.owns(&r.scope));
            if let Some(last) = visible.clone().next_back() {
                latest.push(last);
            }
            history.extend(visible);
        }
        (latest, history)
    }

    pub fn check(
        &self,
        context: &Context,
        refs: &[Reference],
        targets: &[String],
        nested: bool,
    ) -> Result<()> {
        require(refs.len() <= 64, "too many linked objects")?;
        let mut unique = BTreeSet::new();
        for r in refs {
            require(unique.insert(&r.id), "duplicate object")?;
            let obj = self
                .0
                .get(&r.id)
                .and_then(|rows| rows.last())
                .filter(|item| context.owns(&item.scope))
                .ok_or("referenced object unavailable")?;
            require(
                r.rev == obj.rev && !obj.archived,
                "object changed or archived",
            )?;
            require(
                targets.iter().all(|id| obj.scope.contains(id)),
                "outside object assignment",
            )?;
            if obj.kind == "mission" {
                require(!nested, "mission references cannot nest")?;
                self.check(context, &obj.refs, targets, true)?;
            }
        }
        Ok(())
    }

    pub fn save(&mut self, context: &Context, input: &Value) -> Result<Value> {
        let q: Edit = read(input)?;
        require(
            valid_id(&q.id)
                && !q.name.trim().is_empty()
                && q.name.len() <= 96
                && q.name.trim() == q.name
                && !q.name.chars().any(char::is_control),
            "invalid object identity or name",
        )?;
        let old = self.0.get(&q.id).and_then(|rows| rows.last());
        let scope = match old {
            Some(row) => {
                require(context.owns(&row.scope), "object unavailable")?;
                require(
                    q.base == row.rev && q.kind == row.kind && !row.archived,
                    "object changed or archived",
                )?;
                require(
                    q.scope.as_ref().is_none_or(|scope| *scope == row.scope),
                    "scope is pinned",
                )?;
                row.scope.clone()
            }
            None => {
                require(q.base == 0 && !q.archived, "unknown object revision")?;
                q.scope
                    .unwrap_or_else(|| context.vessels.keys().cloned().collect())
            }
        };
        require(
            !scope.is_empty()
                && context.owns(&scope)
                && scope.iter().collect::<BTreeSet<_>>().len() == scope.len(),
            "invalid object assignment",
        )?;
        require(
            q.points.len() <= 512
                && q.points
                    .iter()
                    .all(|[lon, lat]| lon.abs() <= 180. && lat.abs() <= 90.),
            "invalid WGS84 geometry",
        )?;
        if let Some(r) = q.radius_m {
            require((0.0..=100000.).contains(&r), "invalid radius")?;
        }
        let count = q.points.len();
        let valid = match q.kind.as_str() {
            "zone" => count >= 3,
            "hazard" => count >= 1,
            "site" => count == 1,
            "transect" => count >= 2,
            "mission" => !q.refs.is_empty(),
            _ => false,
        };
        require(
            valid && (q.kind == "mission" || q.refs.is_empty()),
            "unsupported object geometry or links",
        )?;
        if !q.archived {
            self.check(context, &q.refs, &scope, true)?;
        }
        let row = Revision {
            id: q.id.clone(),
            rev: q.base + 1,
            at: context.now,
            actor: context.actor.clone(),
            kind: q.kind,
            name: q.name,
            points: q.points,
            radius_m: q.radius_m,
            refs: q.refs,
            archived: q.archived,
            scope,
        };
        let view = json!(row);
        self.0.entry(q.id).or_default().push(row);
        Ok(view)
    }
}
