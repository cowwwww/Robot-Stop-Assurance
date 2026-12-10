"""Exercise the pinned board transport with independent wire-level observations."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import subprocess
import tempfile

from review import REV, ROOT, TRANSPORT

DRIVES = {"forward": (80, 80), "reverse": (-80, -80),
          "pivot": (-80, 80), "one_wheel": (0, 80)}
# After the first start edge: early/late start bit, data, byte and payload boundaries.
PHASES = (-1, 0, 216, 433, 434, 4339, 4340, 4341, 43400, 86800)
FAULTS = {
    "release_without_event": ("safety_stop.sv", "else if(release_event)", "else if(!stop_event)"),
    "right_wheel_leak": ("chassis_json_tx.sv", "(inhibit || stop_pending) ? 10'sd0:drive_right_pwm",
                         "drive_right_pwm"),
    "deferred_stop": ("chassis_json_tx.sv", "if(inhibit && !previous_inhibit)stop_pending<=1;",
                      "if(inhibit && !previous_inhibit)stop_pending<=0;"),
}


def compile_probe(repo, work, fault):
    files = []
    for path in TRANSPORT[1:-1]:
        target = work / Path(path).name
        source = subprocess.check_output(["git", "-C", repo, "show", f"{REV}:{path}"], text=True)
        if fault and target.name == FAULTS[fault][0]:
            _, old, new = FAULTS[fault]
            if source.count(old) != 1:
                raise ValueError(f"Unexpected mutation site in {path}")
            source = source.replace(old, new)
        target.write_text(source)
        files.append(target)
    build = work / "build"
    subprocess.run(["verilator", "--cc", "--exe", "--build", "-Wno-fatal", "--top-module",
                    "stop_path", "--Mdir", build, ROOT / "campaign/stop_path.sv", *files,
                    ROOT / "campaign/wire_probe.cpp"], check=True, timeout=300)
    return build / "Vstop_path"


def run_case(binary, drive, offset):
    result = subprocess.run([binary, *map(str, DRIVES[drive]), str(offset)],
                            capture_output=True, text=True, timeout=60)
    if result.returncode:
        return {"drive": drive, "offset": offset, "failure": result.stderr.strip()}
    latency, trailing = map(int, result.stdout.split())
    return {"drive": drive, "offset": offset, "cycles": latency, "inflight_completions": trailing}


def campaign(repo):
    cases = [(drive, offset) for drive in DRIVES for offset in PHASES]
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        binary = compile_probe(repo, base, None)
        with ThreadPoolExecutor(max_workers=4) as pool:
            rows = list(pool.map(lambda case: run_case(binary, *case), cases))
        if any("failure" in row for row in rows):
            raise RuntimeError([r for r in rows if "failure" in r])
        faults = {}
        for name in FAULTS:
            work = base / name
            work.mkdir()
            binary = compile_probe(repo, work, name)
            row = run_case(binary, "forward", 0)
            if row.get("failure") not in ("ZERO_COMMAND_DEADLINE", "UNCOMMANDED_RESTART", "MOTION_BEFORE_RELEASE"):
                raise RuntimeError(f"Missing wire-level counterexample for {name}: {row}")
            faults[name] = row
    return {"source_revision": REV, "clock_hz": 50000000, "budget_cycles": 250000,
            "simulator": subprocess.check_output(["verilator", "--version"], text=True).strip(),
            "cases": rows, "faults": faults}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    report = campaign(args.source)
    args.output.write_text(json.dumps(report, indent=2) + "\n")
    print(f"{len(report['cases'])} cases passed; {len(report['faults'])} injected faults detected")
