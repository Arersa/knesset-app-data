"""Summarize a YouTube json3 caption file: how many timed lines, coverage, samples."""
import json
import sys
from pathlib import Path

files = sorted(Path(sys.argv[1]).glob("*.json3"))
if not files:
    print("NO CAPTION FILES")
    sys.exit(1)
for f in files:
    events = [e for e in json.loads(f.read_text())["events"] if e.get("segs")]
    lines = [(e["tStartMs"] / 1000, "".join(s.get("utf8", "") for s in e["segs"]).strip()) for e in events]
    lines = [(t, x) for t, x in lines if x]
    print(f"{f.name}: {len(lines)} timed lines, {lines[0][0]:.0f}s to {lines[-1][0]:.0f}s")
    for t, x in lines[:5] + lines[len(lines) // 2: len(lines) // 2 + 5]:
        print(f"  {int(t // 3600)}:{int(t % 3600 // 60):02d}:{int(t % 60):02d}  {x[:80]}")
