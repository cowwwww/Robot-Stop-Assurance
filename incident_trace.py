"""Evaluate a synchronised physical trace against a predeclared clearance."""
import argparse
import json
import math
from pathlib import Path

EVENTS = ("cue_visible", "stop_accepted", "zero_tx", "zero_received", "at_rest")


def interval(record, field, uncertainty):
    value, radius = record[field], record[uncertainty]
    if not all(type(n) in (int, float) and math.isfinite(n) for n in (value, radius)):
        raise ValueError(f"Invalid measurement for {field}")
    if radius < 0:
        raise ValueError(f"Negative uncertainty for {field}")
    return value - radius, value + radius


def analyse(trace):
    records = trace["events"]
    if set(records) - set(EVENTS):
        raise ValueError("Unrecognised trace event")
    times = {}
    for event, record in records.items():
        if not isinstance(record["source"], str) or not record["source"].strip():
            raise ValueError(f"Missing evidence reference for {event}")
        times[event] = interval(record, "time_ms", "uncertainty_ms")
    previous = None
    for event in EVENTS:
        if event not in times:
            continue
        lo, hi = times[event]
        if previous is not None and hi < previous:
            raise ValueError(f"Impossible event order at {event}")
        previous = lo if previous is None else max(previous, lo)
    stages = {}
    for first, last in zip(EVENTS, EVENTS[1:]):
        if first in times and last in times:
            a, b = times[first], times[last]
            stages[f"{first}_to_{last}"] = [max(0, b[0] - a[1]), b[1] - a[0]]
    result = {"stage_bounds_ms": stages, "missing_events": [e for e in EVENTS if e not in times],
              "clearance_result": "insufficient_evidence"}
    if result["missing_events"] or "distance" not in trace:
        return result
    distance = trace["distance"]
    if not isinstance(distance["source"], str) or not distance["source"].strip():
        raise ValueError("Missing distance evidence reference")
    travel = interval(distance, "travel_mm", "travel_error_mm")
    clearance = interval(distance, "clearance_mm", "clearance_error_mm")
    if travel[1] < 0 or clearance[0] <= 0 or distance["travel_mm"] < 0:
        raise ValueError("Invalid travel or clearance")
    margin = [clearance[0] - travel[1], clearance[1] - max(0, travel[0])]
    result["remaining_clearance_mm"] = margin
    if margin[0] > 0:
        result["clearance_result"] = "inside_for_this_trace"
    elif margin[1] < 0:
        result["clearance_result"] = "overrun_for_this_trace"
    else:
        result["clearance_result"] = "boundary_within_uncertainty"
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trace", type=Path)
    try:
        print(json.dumps(analyse(json.loads(parser.parse_args().trace.read_text())), indent=2))
    except (KeyError, TypeError, ValueError, OSError) as exc:
        parser.exit(2, f"Invalid trace: {exc}\n")
