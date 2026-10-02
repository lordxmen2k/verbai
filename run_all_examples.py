"""Run every examples/*.verbai file and report pass/fail."""
import subprocess
import sys
from pathlib import Path

examples = sorted(Path("examples").glob("*.verbai"))
total = len(examples)
passed = 0
failed = []
for path in examples:
    r = subprocess.run(
        [sys.executable, "-m", "verbai", "run", str(path)],
        capture_output=True,
        text=True,
    )
    status = "PASS" if r.returncode == 0 else "FAIL"
    if status == "PASS":
        passed += 1
        out = r.stdout.strip()
        print(f"{status}  {path.name}  -> {out[:60]!r}")
    else:
        failed.append(path.name)
        err = (r.stderr or r.stdout).strip().splitlines()
        first = err[-1] if err else "(no output)"
        print(f"{status}  {path.name}  -> {first[:120]}")
print(f"\n{passed}/{total} examples passed")
if failed:
    print("FAILED:", ", ".join(failed))
    sys.exit(1)