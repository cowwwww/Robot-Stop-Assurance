"""Replay the FPGA stop path against a pinned source tree."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import tempfile

REV = "6aa44da5ef5c6d8a310ceed2cb588b7dcf500601"
ROOT = Path(__file__).resolve().parent
LATCH = "rtl/safety/safety_stop.sv"
TRANSPORT = ["board/tb/test_stop_latency_transport.sv", LATCH,
             "board/rtl/course_uart_tx.sv", "board/rtl/chassis_json_tx.sv",
             "board/rtl/stop_latency_meter.sv"]


def command(args, **kwargs):
    return subprocess.run(args, check=True, **kwargs)


def simulate(top, files, build):
    command(["verilator", "--binary", "--timing", "-Wno-fatal", "--top-module", top,
             "--Mdir", str(build), *map(str, files)], timeout=300)
    run = command([str(build / ("V" + top))], capture_output=True, text=True, timeout=180)
    print(run.stdout)
    return run.stdout


def review(repo):
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        hashes = {}
        # Read immutable blobs so uncommitted edits cannot contaminate the replay.
        for name in TRANSPORT:
            data = subprocess.check_output(["git", "-C", str(repo), "show", f"{REV}:{name}"])
            (work / Path(name).name).write_bytes(data)
            hashes[name] = hashlib.sha256(data).hexdigest()
        source = work / "safety_stop.sv"
        bench = ROOT / "latch_review.sv"
        hashes[bench.name] = hashlib.sha256(bench.read_bytes()).hexdigest()
        latch = simulate("latch_review", [bench, source], work / "latch")
        if "PASS all 16 latch transitions" not in latch:
            raise ValueError("Missing latch completion marker")
        raw = simulate("test_stop_latency_transport", [work / Path(f).name for f in TRANSPORT],
                       work / "transport")
        rows = [dict(trial=int(i), source=int(s), cycles=int(c)) for i, s, c in
                re.findall(r"^LATENCY trial=(\d+) source=(\d+) cycles=(\d+)", raw, re.M)]
        if [r["trial"] for r in rows] != list(range(1, 13)) or "PASS real UART" not in raw:
            raise ValueError("Incomplete transport evidence")
        return dict(source_revision=REV, sha256=hashes,
                    simulator=subprocess.check_output(["verilator", "--version"], text=True).strip(),
                    latch_transitions=16, clock_hz=50_000_000, trials=rows,
                    maximum_ms=max(r["cycles"] for r in rows) / 50_000)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="local clone of FPGA-vision-robot")
    parser.add_argument("--output", type=Path, help="write a JSON evidence record on success")
    args = parser.parse_args()
    result = json.dumps(review(args.source), indent=2) + "\n"
    print(result)
    if args.output:
        args.output.write_text(result)
