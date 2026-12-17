"""Measure this goal's elapsed, blocked-tool and background-command intervals.

Only timestamps, command identities and public tool metadata enter the report.
Intervals are clipped to the goal window and merged before summing, so parallel
commands and overlapping tool calls do not double-count elapsed time. Non-tool
time is work/orchestration plus unclassified latency, not a measure of useful
coding. Command durations can overlap that work and are reported separately.
"""

import argparse
from collections import defaultdict
from datetime import datetime
import json
from pathlib import Path
import re


def union(intervals):
    """Merge overlapping millisecond intervals."""
    result = []
    for start, end in sorted(intervals):
        if end <= start:
            continue
        if result and start <= result[-1][1]:
            result[-1] = (result[-1][0], max(end, result[-1][1]))
        else:
            result.append((start, end))
    return result


def intersect(left, right):
    """Return overlap of two merged interval collections."""
    result = []
    i = j = 0
    while i < len(left) and j < len(right):
        a, b = left[i]
        c, d = right[j]
        if min(b, d) > max(a, c):
            result.append((max(a, c), min(b, d)))
        if b < d:
            i += 1
        else:
            j += 1
    return union(result)


def seconds(intervals):
    """Sum already merged intervals in seconds."""
    return sum(b - a for a, b in intervals) / 1000


def category(command):
    """Classify a command by its invoked operation, retaining mixed commands."""
    prepare = bool(
        re.search(r"(?:boat_analysis\.cli|boat_analysis cli) prepare", command)
    )
    test = bool(re.search(r"(?:-m pytest|tools\.testing)", command))
    if prepare and test:
        return "preparation and tests combined"
    if prepare:
        return "model preparation/build"
    if test:
        return "pytest validation"
    if "recollect.py" in command or "--collect-only" in command:
        return "test collection"
    if "render_articles.py" in command or "publishing.build" in command:
        return "rendering/publication checks"
    if "mcp_execution_probe.py" in command or "desktop_context.py" in command:
        return "MCP execution/provenance probes"
    if "migration.py" in command or "query_edit.py" in command:
        return "native model authoring"
    if "profile_" in command:
        return "performance profiling"
    return "other commands"


def main():
    """Read one explicitly identified session and write aggregate timing evidence."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("session", type=Path)
    parser.add_argument("--start", required=True, type=int, help="Unix seconds")
    parser.add_argument("--end", required=True, type=int, help="Unix seconds")
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    lower, upper = args.start * 1000, args.end * 1000
    calls, completed, items, turns, starts, ends = {}, [], [], [], [], {}
    for line in args.session.open(encoding="utf-8"):
        record = json.loads(line)
        payload = record.get("payload", {})
        kind = payload.get("type")
        timestamp = int(
            datetime.fromisoformat(
                record["timestamp"].replace("Z", "+00:00")
            ).timestamp()
            * 1000
        )
        if record["type"] == "response_item":
            if kind in ("custom_tool_call", "function_call"):
                calls[payload.get("call_id")] = (timestamp, payload)
            elif kind in ("custom_tool_call_output", "function_call_output"):
                if original := calls.pop(payload.get("call_id"), None):
                    completed.append((original[0], timestamp, original[1]))
        if record["type"] == "event_msg":
            if kind == "task_complete":
                end = payload["completed_at"] * 1000
                turns.append((end - payload["duration_ms"], end))
                ends[payload["turn_id"]] = end
            elif kind == "task_started":
                starts.append((payload["started_at"] * 1000, payload["turn_id"]))
            elif kind == "item_completed":
                items.append(
                    (
                        payload["started_at_ms"],
                        payload["completed_at_ms"],
                        payload["item"],
                    )
                )

    def clipped(intervals):
        return union((max(a, lower), min(b, upper)) for a, b in intervals)

    inferred = []
    for index, (start, identity) in enumerate(starts):
        if identity not in ends and start < upper:
            end = starts[index + 1][0] if index + 1 < len(starts) else upper
            inferred.append((start, end))
    active = clipped([*turns, *inferred])
    tool = intersect(clipped((a, b) for a, b, _ in completed), active)
    compaction = intersect(
        clipped((a, b) for a, b, i in items if i["type"] == "ContextCompaction"), active
    )
    overhead_overlap = intersect(tool, compaction)
    tasks = []
    groups = defaultdict(list)
    for a, b, item in items:
        if b <= lower or a >= upper or item["type"] != "CommandExecution":
            continue
        command = item["command"]
        command = command[-1] if isinstance(command, list) else command
        intervals = intersect(clipped([(a, b)]), active)
        group = category(command)
        groups[group].append(intervals)
        tasks.append(
            dict(
                id=item["id"],
                processId=item.get("process_id"),
                category=group,
                elapsedSeconds=seconds(intervals),
                toolBlockedDuringJobSeconds=seconds(intersect(intervals, tool)),
                exitCode=item.get("exit_code"),
                command=command,
                receipts=re.findall(
                    r"[\w./\\-]*test-ownership[\w./\\-]*\.(?:xml|log|json)", command
                ),
                outputTail=item.get("aggregated_output", "")[-1200:],
            )
        )
    category_totals = {}
    for group, spans in groups.items():
        merged = union(interval for span in spans for interval in span)
        category_totals[group] = dict(
            count=len(spans),
            elapsedUnionSeconds=seconds(merged),
            cumulativeJobSeconds=sum(seconds(span) for span in spans),
            toolBlockedDuringJobsSeconds=seconds(intersect(merged, tool)),
        )
    all_jobs = union(
        interval for spans in groups.values() for span in spans for interval in span
    )
    by_type = {}
    for kind in {i["type"] for _, _, i in items}:
        spans = intersect(
            clipped((a, b) for a, b, i in items if i["type"] == kind), active
        )
        by_type[kind] = seconds(spans)
    report = dict(
        startUnix=args.start,
        endUnix=args.end,
        interruptedTurnIntervalsInferred=inferred,
        wallSeconds=(upper - lower) / 1000,
        activeSeconds=seconds(active),
        outsideActiveTurnsSeconds=(upper - lower) / 1000 - seconds(active),
        blockedToolSeconds=seconds(tool),
        contextCompactionSeconds=seconds(compaction) - seconds(overhead_overlap),
        nonToolWorkAndOtherOverheadSeconds=seconds(active)
        - seconds(union([*tool, *compaction])),
        commandRunningUnionSeconds=seconds(all_jobs),
        commandRunningWithoutBlockedToolSeconds=seconds(all_jobs)
        - seconds(intersect(all_jobs, tool)),
        matchedToolCalls=sum(
            bool(intersect(clipped([(a, b)]), active)) for a, b, _ in completed
        ),
        itemDurationsSeconds=by_type,
        commandCategories=category_totals,
        longestCommands=sorted(
            tasks, key=lambda item: item["elapsedSeconds"], reverse=True
        )[:40],
        limitations=[
            "Blocked tool time includes tool latency, file reads and edits, not only tests.",
            "Non-tool time includes reasoning, authoring tool arguments, updates and unclassified runtime latency; it does not measure productive coding.",
            "Command elapsed durations overlap work and cannot be added to blocked tool time.",
            "Blocked time during a command may include unrelated tools; it is not exact attribution of each wait to that command.",
            "Grouped elapsed command time can overlap other groups; combined preparation/test commands are kept separate.",
        ],
    )
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(
        json.dumps(
            {
                k: v
                for k, v in report.items()
                if k not in ("longestCommands", "limitations")
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
