#!/usr/bin/env python3
"""Measures how much CPU the map costs Herdr in a few fixed views, and compares it with a saved baseline.

Run it after every change that could cost CPU, with Herdr open. Measure a preview copy, not the installed mod:
  python3 tools/install_preview.py                          # installs mods/silk-next and its layout
  python3 tools/cpu_check.py --mod silk-next --layout silk-next --trials 3 --label "what changed"

  tools/.venv/bin/python tools/cpu_check.py                  # measure every view and compare with the baseline
  tools/.venv/bin/python tools/cpu_check.py --save           # measure and keep the result as the new baseline
  tools/.venv/bin/python tools/cpu_check.py --only band,close --seconds 12
  tools/.venv/bin/python tools/cpu_check.py --profile band   # what each layer of the map costs on its own
  tools/.venv/bin/python tools/cpu_check.py --try '{"off": ["rivers"]}'   # any bench.js setting, in the band

The map reads bench.js beside its main.js when it opens: a view to open at, layers to leave out, still or moving. The
file is put back afterwards.

Herdr also spends CPU on its terminals: an agent at work in a visible pane can add 30 points. So each view is measured
between two readings of a floor, the map standing still with every layer off, and its cost is what it takes above
that floor. A view whose floor moved by more than 4 points while it was measured is measured again.

Results go to cpu-history.jsonl, the baseline to cpu-baseline.json. A view fails when its cost is more than 20% and
3 points above the baseline's. That is a regression check only: the goals in plans/the-long-journey.md are separate.

--layout shows that layout while measuring and switches back to the one shown before, whatever happens. bench.js
gets its original bytes back at the end, even after an error."""
import argparse
import json
import statistics
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
MODS = Path.home() / ".config/herdr-app/mods"
# The map's layers bench.js can leave out.
LAYERS = ["ground", "water", "haze", "life", "sky", "night", "bodies", "fog", "regions", "rivers", "ranges", "peaks", "towns",
          "strip", "fete", "trail", "ride", "tags", "kingdoms", "lakes", "routes", "rings"]
# name: (opened as a dialog?, bench.js setting)
VIEWS = {
    "band": (False, {}),
    "ride": (False, {"ride": True}),
    "whole": (True, {"zoom": 1, "x": 1450, "y": 530}),
    "close": (True, {"zoom": 2.6, "x": 1980, "y": 800}),
    "west": (True, {"zoom": 1.6, "x": 700, "y": 560}),
    "still": (True, {"zoom": 2.6, "x": 1980, "y": 800, "still": True}),
}
FLOOR = (False, {"still": True, "off": LAYERS})


def herdr(*args):
    done = subprocess.run(["herdr-app", *args], capture_output=True, text=True)
    if done.returncode != 0:
        raise RuntimeError(f"herdr-app {' '.join(args)} failed: {done.stderr.strip() or done.stdout.strip()}")
    return done.stdout


def revision():
    done = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True, cwd=HERE)
    dirty = subprocess.run(["git", "status", "--porcelain", "--", "."], capture_output=True, text=True, cwd=HERE.parent).stdout.strip()
    return done.stdout.strip() + ("+changes" if dirty else "")


class Bench:
    def __init__(self, mod, seconds, layout=None):
        self.mod, self.seconds, self.file = mod, seconds, MODS / mod / "bench.js"
        if not self.file.exists():
            sys.exit(f"{self.file} is missing: the mod must import BENCH from ./bench.js")
        self.original = self.file.read_bytes()
        self.shown = json.loads(herdr("status")).get("layout")
        self.layout = layout
        if layout and layout != self.shown:
            herdr("do", "layout.switch", json.dumps({"name": layout}))
            time.sleep(3)
        pids = subprocess.run(["pgrep", "-f", "Herdr.app/Contents/MacOS/Herdr"], capture_output=True, text=True).stdout.split()
        if not pids:
            sys.exit("Herdr is not running")
        self.pid = pids[0]

    def reading(self, dialog, setting):
        """The median CPU, in % of one core, with the map set up so."""
        self.file.write_text(f"export const BENCH = {json.dumps({'awake': True, 'ride': False, **setting})};\n")
        herdr("do", "overlay.close")
        time.sleep(1.5)
        if dialog:
            herdr("do", "mod.open", json.dumps({"name": self.mod}))
        time.sleep(4.5)
        out = subprocess.run(["top", "-l", str(self.seconds + 1), "-s", "1", "-pid", self.pid, "-stats", "cpu"],
                             capture_output=True, text=True).stdout
        values = [float(v) for v in out.split() if v.replace(".", "", 1).isdigit()][1:]
        if len(values) < max(3, self.seconds // 2):
            raise RuntimeError(f"top gave {len(values)} CPU samples for {self.seconds} seconds")
        return statistics.median(values)

    def cost(self, dialog, setting, floor):
        """What a setting takes above the floor, and the floor after it. Measured again if the floor moved."""
        now = after = floor
        for _ in range(2):
            now = self.reading(dialog, setting)
            after = self.reading(*FLOOR)
            if abs(after - floor) <= 4:
                break
            floor = after
        return round(now - (floor + after) / 2, 1), round((floor + after) / 2, 1), after

    def close(self):
        self.file.write_bytes(self.original)
        try:
            herdr("do", "overlay.close")
        finally:
            if self.layout and self.shown and self.layout != self.shown:
                herdr("do", "layout.switch", json.dumps({"name": self.shown}))


def views(bench, only, trials):
    """Each view measured `trials` times, interleaved, as the median cost with its spread."""
    runs, floor = {}, bench.reading(*FLOOR)
    for trial in range(trials):
        for name, (dialog, setting) in VIEWS.items():
            if only and name not in only:
                continue
            cost, base, floor = bench.cost(dialog, setting, floor)
            errors = json.loads(herdr("status") or "{}").get("errors", [])
            runs.setdefault(name, []).append((cost, base, errors))
            print(f"  {name:6s} {cost:5.1f} points above the floor ({base:.1f}%){'  ERRORS' if errors else ''}", flush=True)
    results = {}
    for name, rs in runs.items():
        costs = [r[0] for r in rs]
        errors = [e for r in rs for e in r[2]]
        results[name] = {"cost": round(statistics.median(costs), 1), "floor": round(statistics.median(r[1] for r in rs), 1),
                         "spread": [min(costs), max(costs)], "trials": len(costs), **({"errors": errors} if errors else {})}
    return results


def profile(bench, view):
    """What each layer costs on its own: every layer off, then each alone."""
    dialog, setting = VIEWS[view]
    floor = bench.reading(*FLOOR)
    for name, off in [("nothing", LAYERS)] + [(layer, [x for x in LAYERS if x != layer]) for layer in LAYERS]:
        cost, _, floor = bench.cost(dialog, {**setting, "off": off}, floor)
        print(f"  {name:8s} {cost:5.1f}", flush=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--mod", default="silk-road")
    ap.add_argument("--seconds", type=int, default=8, help="seconds per reading")
    ap.add_argument("--only", default="", help="comma-separated views: " + ",".join(VIEWS))
    ap.add_argument("--save", action="store_true", help="keep this run as the baseline")
    ap.add_argument("--label", default="", help="a note for the history, such as what changed")
    ap.add_argument("--profile", metavar="VIEW", help="what each layer of the map costs on its own in one view")
    ap.add_argument("--layout", help="show this layout while measuring, then switch back")
    ap.add_argument("--trials", type=int, default=1, help="measure each view this many times; the median is kept")
    ap.add_argument("--try", dest="tries", metavar="JSON", action="append", help="measure the band with this bench.js setting")
    a = ap.parse_args()
    bench = Bench(a.mod, a.seconds, a.layout)
    try:
        if a.profile:
            print(f"Profiling {a.mod} in the {a.profile} view: points of CPU above the floor.")
            profile(bench, a.profile)
            return
        if a.tries:
            floor = bench.reading(*FLOOR)
            for raw in a.tries:
                cost, base, floor = bench.cost(False, json.loads(raw.replace('"ALL"', json.dumps(LAYERS))), floor)
                print(f"  {cost:5.1f} above the floor ({base:.1f}%)  {raw}", flush=True)
            return
        print(f"Measuring {a.mod}, {a.seconds}s per reading. Keep Herdr open; it need not be in front.")
        results = views(bench, set(filter(None, a.only.split(","))), a.trials)
    finally:
        bench.close()
    run = {"at": datetime.now().isoformat(timespec="seconds"), "mod": a.mod, "label": a.label, "revision": revision(),
           "app": herdr("--version").strip(), "views": results}
    with open(HERE / "cpu-history.jsonl", "a") as f:
        f.write(json.dumps(run) + "\n")
    base_path = HERE / "cpu-baseline.json"
    if a.save or not base_path.exists():
        base_path.write_text(json.dumps(run, indent=1) + "\n")
        print(f"\nSaved as the baseline: {base_path}")
        return
    base, failed = json.loads(base_path.read_text())["views"], []
    print(f"\n  view    now  baseline  change   (baseline from {json.loads(base_path.read_text())['at']})")
    for name, r in results.items():
        if name not in base or "cost" not in base[name]:
            continue
        b = base[name]["cost"]
        worse = r["cost"] > b * 1.2 + 3
        failed += [name] if worse else []
        print(f"  {name:6s} {r['cost']:5.1f}   {b:5.1f}   {r['cost'] - b:+5.1f}{'   TOO HIGH' if worse else ''}")
    if failed:
        sys.exit(f"\nCPU went up in: {', '.join(failed)}")
    print("\nCPU check passed.")


if __name__ == "__main__":
    main()
