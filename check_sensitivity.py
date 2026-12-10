"""Check that the latch bench rejects an intentionally faulty priority rule."""
from pathlib import Path
import argparse
import subprocess
import tempfile

from review import LATCH, REV, ROOT

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    args = parser.parse_args()
    original = subprocess.check_output(["git", "-C", str(args.source), "show",
                                        f"{REV}:{LATCH}"], text=True)
    guard = "if(reset || stop_event)"
    if original.count(guard) != 1:
        raise ValueError("Unexpected latch source")
    with tempfile.TemporaryDirectory() as directory:
        work = Path(directory)
        mutant = work / "safety_stop.sv"
        mutant.write_text(original.replace(guard, "if(reset || (stop_event && !release_event))"))
        build = work / "build"
        subprocess.run(["verilator", "--binary", "--timing", "-Wno-fatal", "--top-module",
                        "latch_review", "--Mdir", str(build), ROOT / "latch_review.sv",
                        mutant], check=True, timeout=300)
        result = subprocess.run([build / "Vlatch_review"], cwd=work, capture_output=True,
                                text=True, timeout=60)
        diagnostic = "reset=0 stop=1 release=1 expected=1 observed=0"
        if result.returncode == 0 or diagnostic not in result.stdout + result.stderr:
            raise RuntimeError("Mutant did not fail at the expected assertion")
        print("Detected injected priority error:", diagnostic)
