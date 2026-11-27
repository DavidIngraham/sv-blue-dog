"""Sampled hypothetical observations; future truth tracks never reach guidance."""

from dataclasses import dataclass
import math
import numpy as np
from shapely.geometry import LineString
from .traffic import Traffic


@dataclass(frozen=True)
class SensorEnvelope:
    """Declare hypothetical ranges, sampling, latency, errors, and track expiry."""

    craft_range_m: float
    low_range_m: float
    weed_range_m: float
    cooperative_range_m: float = 0.0
    period_s: float = 1.0
    latency_s: float = 0.0
    miss_probability: float = 0.0
    error_m: float = 0.0
    expiry_s: float = 10.0
    night_factor: float = 1.0

    def __post_init__(self):
        values = tuple(self.__dict__.values())
        if not all(math.isfinite(v) and v >= 0 for v in values):
            raise ValueError("Finite nonnegative observation parameters required")
        if (
            self.period_s <= 0
            or self.expiry_s <= 0
            or not 0 <= self.miss_probability <= 1
            or not 0 <= self.night_factor <= 1
        ):
            raise ValueError("Invalid observation probability or clock")


class Observations:
    """Generate delayed, imperfect contact tracks without exposing future truth to guidance."""

    def __init__(
        self,
        envelope,
        seed=0,
        *,
        night=False,
        dropouts=(),
        clearance_allowance_m=0.0,
        observe_navigation_facts=False,
    ):
        self.envelope, self.seed, self.night = envelope, seed, night
        self.observe_navigation_facts = observe_navigation_facts
        self.dropouts = tuple(dropouts)
        if not math.isfinite(clearance_allowance_m) or clearance_allowance_m < 0:
            raise ValueError("Nonnegative observation clearance allowance required")
        self.clearance_allowance_m = clearance_allowance_m
        if any(
            not (math.isfinite(a) and math.isfinite(b) and 0 <= a < b)
            for a, b in self.dropouts
        ):
            raise ValueError("Invalid dropout interval")
        self.start_time = 0.0
        self.next_sample = 0.0
        self.sample = 0
        self.pending, self.tracks, self.trace = [], {}, []
        self.last_time = -1.0

    def activate(self, seconds):
        """Set first sampling time for an unused provider; reject reuse or invalid time."""
        if (
            self.last_time >= 0
            or self.sample
            or not math.isfinite(seconds)
            or seconds < 0
        ):
            raise ValueError("Only an unused observation provider can be activated")
        self.start_time = self.next_sample = float(seconds)

    def next_boundary(self, seconds):
        """Return the next sample, delivery, or expiry time after the supplied seconds."""
        times = [
            self.next_sample,
            *[p[0] for p in self.pending],
            *[p[1] + self.envelope.expiry_s for p in self.tracks.values()],
        ]
        return min((t for t in times if t > seconds + 1e-9), default=math.inf)

    def observe(self, truth, own_position, seconds):
        """Advance sampling/delivery/expiry and return extrapolated observed contacts.

        truth supplies scenario actors only to the observation layer. Guidance receives
        estimated tracks with explicit latency and error, not future truth positions."""
        if seconds < self.last_time:
            raise ValueError("Observation clock must be monotone")
        self.last_time = seconds
        e = self.envelope
        if seconds + 1e-9 >= self.next_sample:
            # The integrator visits each sample boundary; do not fabricate past
            # ownship positions if a caller skipped a sample.
            if seconds - self.next_sample > 1e-7:
                raise ValueError("Missed observation sampling boundary")
            outage = any(a <= seconds < b for a, b in self.dropouts)
            for i, actor in enumerate(truth):
                if not actor.start_seconds <= seconds <= actor.end_seconds:
                    continue
                rng = np.random.default_rng(
                    np.random.SeedSequence([self.seed, i, self.sample])
                )
                missed = rng.random() < e.miss_probability
                radius = {"low": e.low_range_m, "weed": e.weed_range_m}.get(
                    actor.target_kind, e.craft_range_m
                )
                radius *= (
                    e.night_factor
                    if self.night and actor.target_kind != "weed"
                    else 1.0
                )
                if actor.ais_equipped:
                    radius = max(radius, e.cooperative_range_m)
                point = actor.position(seconds)
                # Circumscribed extent can trigger earlier than a rectangular hull.
                # This is an optimistic acquisition proxy, not qualified range.
                distance = max(
                    0.0,
                    np.linalg.norm(point - own_position)
                    - math.hypot(actor.length_m, actor.beam_m) / 2,
                )
                if outage or missed or radius <= 0 or distance > radius:
                    continue
                angle = rng.uniform(0, 2 * math.pi)
                observed = point + e.error_m * np.array(
                    [math.cos(angle), math.sin(angle)]
                )
                earlier = max(actor.start_seconds, seconds - 0.01)
                velocity = (
                    (point - actor.position(earlier)) / (seconds - earlier)
                    if seconds > earlier
                    else np.zeros(2)
                )
                # Exact instantaneous speed is a stated hypothesis, not a peek at
                # future vertices. Later reversals cannot be forecast from truth.
                contact = (i, seconds, observed, velocity, actor)
                self.pending.append((seconds + e.latency_s, contact))
                self.trace.append(
                    dict(
                        sampleSeconds=seconds,
                        deliverySeconds=seconds + e.latency_s,
                        actor=actor.name,
                        distanceM=float(distance),
                    )
                )
            self.sample += 1
            self.next_sample = self.start_time + self.sample * e.period_s
        for due, contact in self.pending:
            if due <= seconds + 1e-9:
                i, sampled, point, velocity, actor = contact
                self.tracks[i] = (actor, sampled, point, velocity)
        self.pending = [(due, c) for due, c in self.pending if due > seconds + 1e-9]
        self.tracks = {
            i: c for i, c in self.tracks.items() if seconds - c[1] < e.expiry_s
        }
        contacts = []
        for i, (actor, sampled, point, velocity) in self.tracks.items():
            position = point + velocity * (seconds - sampled)
            speed = float(np.linalg.norm(velocity))
            endpoint = (
                position + velocity * 3600 if speed else position + np.array([1.0, 0.0])
            )
            contacts.append(
                Traffic(
                    actor.name,
                    LineString([position, endpoint]),
                    seconds,
                    speed,
                    actor.length_m + 2 * e.error_m,
                    actor.beam_m + 2 * e.error_m,
                    actor.clearance_m + self.clearance_allowance_m,
                    stationary_seconds=3600.0,
                    target_kind=actor.target_kind,
                    ais_equipped=actor.ais_equipped,
                    source_id=i,
                    navigation_facts=dict(actor.navigation_facts)
                    if self.observe_navigation_facts
                    else {},
                )
            )
        return contacts

    def summary(self):
        """Return sampling diagnostics and the explicit limits of the sensor hypothesis."""
        return dict(
            mode="sampled_hypothesis",
            samples=self.sample,
            deliveredOrPendingDetections=len(self.trace),
            clearanceAllowanceM=self.clearance_allowance_m,
            navigationFactsObserved=self.observe_navigation_facts,
            trace=self.trace,
            physicalValidation=False,
            scope="Range, Bernoulli misses, latency, bounded position error, expiry and scheduled outages; exact instantaneous velocity/extent; no false positives or measured sensor physics",
        )
