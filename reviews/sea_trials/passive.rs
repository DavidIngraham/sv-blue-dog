// Read-only diagnostics appended to the private river/reach.rs copy only.
// The active pilot always latches. No proposal, grant, transmission or motor
// command is issued. A clear sweep and fresh inputs are necessary conditions
// for later study of an independently reviewed, unpowered alternative.
impl Simulation {
    pub(super) fn passive_screen(&self) -> Option<Value> {
        let now = self.elapsed;
        let at = self.stats.abort?;
        if now < at || now - at > 6000 {
            return None;
        }
        let inputs = &self.ctrl.inputs;
        let b = inputs.at(now);
        let r = self.job.reach.as_deref().filter(|j| j.enabled)?;
        let source = r.mount.as_deref()?;
        let mut destination = r.region?;
        let copy = RefCell::new(Passage::new(source.header, destination));
        let map = Chart::regional(source, &copy, r.policy)?;
        let mut n = self.navigator.clone();
        n.log = geography::Journal::default();
        let located = b.nav_valid && inputs.fresh(GNSS, now) && inputs.attitude_fresh(now);
        n.inhibited(&map, located.then_some(&b), now);
        let scan = inputs
            .scan()
            .filter(|p| timely_scan(p, now) && inputs.fresh(SCAN, now));
        let clear = scan.is_some_and(|p| p.count == 0) && b.encounter.is_none();
        let protected = self.ctrl.goal.reserve
            + self.navigator.log.return_wh
            + self.navigator.log.outward_wh
            + r.policy.watts * 6.0 / 3600.0;
        let mut result = json!({
            "sweep": n.log, "fresh": inputs.all(now),
            "clear": clear, "contacts": scan.map(|p|p.count),
            "located": located, "status":inputs.fresh(STATUS,now),
            "tilt": b.outside_tilt(), "emergency": inputs.denied,
            "health": inputs.drive_health.as_ref().is_none_or(|d|d.healthy(now)),
            "protectedMarginWh": b.wh - protected,
            "inhibited": self.ctrl.record.lost || self.ctrl.record.abort!=Fault::None,
            "returnCheck": "unavailable"
        });
        // Evaluate BD02 eligibility on a scratch passage, only AFTER a
        // credible wind measurement and a clear motionless interval. No
        // route stored in the live controller is modified or resumed.
        if n.log.reason != 14 || !located || !clear || !inputs.all(now) || b.wh <= protected {
            return Some(result);
        }
        if self.ctrl.inside_disk(&b, now, [0., 0.], 3.) {
            result["returnCheck"] = json!("within");
            return Some(result);
        }
        destination.target = [0., 0.];
        let Some(floor) = n.floor(r.policy, now) else {
            return Some(result);
        };
        let pos = [b.x, b.y];
        let mut v = Passage::new(source.header, destination);
        if let Err(error) = v.redirect(source, &mut Box::new(Search::EMPTY), r.policy, floor, pos) {
            result["returnCheck"] = json!(format!("{error:?}"));
            return Some(result);
        }
        let next = v.active().1;
        let mut preview = Output {
            mode: Mode::Sail,
            heading: (next[1] - b.y).atan2(next[0] - b.x),
            ..Default::default()
        };
        let route = RefCell::new(v);
        let local = Chart::regional(source, &route, r.policy)?;
        let mut guard = self.navigator.clone();
        guard.log = geography::Journal::default();
        let checked = guard.guard(
            &local,
            &b,
            now,
            b.x.hypot(b.y),
            self.ctrl.goal.reserve,
            false,
            &mut preview,
        );
        result["returnCheck"] = if checked.is_ok() {
            json!("clear")
        } else {
            json!(guard.log.reason)
        };
        Some(result)
    }
}
