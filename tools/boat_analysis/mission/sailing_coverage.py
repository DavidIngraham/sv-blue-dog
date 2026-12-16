"""Place time-stamped Rust observation opportunities on a monitoring timeline.

This is a measurement ledger, independent of the conceptual campaign's kinematic
propagator. It never fabricates a return leg, recharge or an instrument verdict.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Visit:
    """One non-overlapping sortie, with absolute campaign time in milliseconds.

    The first departure needs no intervention. Each subsequent departure must
    explicitly identify a repositioning intervention. A provided acceptance set
    contains local sample timestamps after independent quality assessment.
    """

    start_ms: int
    metrics: dict
    repositioned: bool = False
    accepted_ms: frozenset[int] | None = None


def coverage(visits: list[Visit], horizon_ms: int, revisit_ms: int):
    """Count useful windows and longest gaps including leading and trailing loss.

    Multiple visits must concern the same study route. Energy continuity and
    the physical feasibility of human intervention require separate histories.
    Empty acceptance evidence differs from an evaluated rejection of every sample.
    """
    if horizon_ms <= 0 or revisit_ms <= 0:
        raise ValueError("Expected positive horizon and revisit interval")
    end = requests = interventions = 0
    eligible = []
    accepted = []
    assessed = bool(visits)
    for index, visit in enumerate(visits):
        m = visit.metrics
        if visit.start_ms < end or (index and not visit.repositioned):
            raise ValueError("Overlapping visit or unrecorded relaunch")
        end = visit.start_ms + m["time_ms"]
        if end > horizon_ms or end < visit.start_ms:
            raise ValueError("Visit outside campaign")
        interventions += int(visit.repositioned)
        requests += m["retrieval_requests"]
        stamps = m["samples_ms"]
        if stamps != sorted(set(stamps)) or any(
            t < 0 or t > m["time_ms"] for t in stamps
        ):
            raise ValueError("Invalid observation timeline")
        eligible.extend(visit.start_ms + t for t in stamps)
        if visit.accepted_ms is None:
            assessed = False
        elif not visit.accepted_ms.issubset(stamps):
            raise ValueError("Unknown accepted sample")
        else:
            accepted.extend(visit.start_ms + t for t in sorted(visit.accepted_ms))

    def stats(times):
        events = [0, *times, horizon_ms]
        return {
            "samples": len(times),
            "windows": len({t // revisit_ms for t in times if t < horizon_ms}),
            "longest_gap_ms": max(b - a for a, b in zip(events, events[1:])),
        }

    return {
        "scheduled": (horizon_ms + revisit_ms - 1) // revisit_ms,
        "eligible": stats(eligible),
        "accepted": stats(accepted) if assessed else None,
        "interventions": interventions,
        "retrieval_requests": requests,
    }
