#!/usr/bin/env python3
"""Shows how full the memory Herdr gives its mods is, and how much of it is The Silk Roads.

All mods in a window share one pool of 256 MB. When it is full every view shows "This view could not be re-rendered".
Herdr keeps the old copy of a mod each time a file in its folder is saved, pictures too, until its mods restart. Herdr
sweeps up garbage only once the pool has grown by half, so with more than about 170 MB in lasting use it never does.

  python3 tools/memory_check.py               # the open window, read from outside: nothing is reloaded
  python3 tools/memory_check.py --watch 30    # again every 30 seconds, until ctrl-c
  python3 tools/memory_check.py --share       # our exact share, measured in a second Herdr with a home of its own

--share takes about 40 seconds and saves its result in memory-baseline.json. The readings of the open window need it:
it names the block sizes that every loaded copy of the mod holds exactly once. Run it after scene.js changes.
macOS only: it reads the window with the system's `heap`, which pauses Herdr for about a second."""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
MOD, HERDR = HERE.parent, HERE.parents[2]
BASELINE = HERE / "memory-baseline.json"
APP = "/Applications/Herdr.app"
MB = 1048576
POOL, SWEPT = 256, 170
# What Herdr itself keeps in small blocks, which the reading from outside cannot tell from the pool.
OWN = 15
RELOADS = 5
PROBE = """import { View, div } from "gpui-kit";
import { checking } from "herdr";
// The largest block that still fits is the room left. Nothing else may be made while one is held. Freed blocks stay
// with the app and swell it by 2 GB, so this never goes in a window in use, and it starts after the app was measured.
const room = () => {
  let lo = 0, hi = 256 * 1048576;
  while (hi - lo > 32768) {
    const mid = (lo + hi) >>> 1;
    let fits = false;
    try { new ArrayBuffer(mid); fits = true; } catch {}
    if (fits) lo = mid; else hi = mid;
  }
  return lo;
};
export default class Probe extends View {
  init(_props, cx) {
    if (checking()) return;
    const beat = (cx) => { console.log(`POOL ${256 - room() / 1048576} MB`); cx.timer.after(500, beat); };
    cx.timer.after(7000, beat);
  }
  render() { return div(); }
}
"""


def windows():
    return subprocess.run(["pgrep", "-ax", "Herdr"], capture_output=True, text=True).stdout.split()


def blocks(pid):
    """The process's memory as {block size: how many}, and its footprint."""
    done = subprocess.run(["heap", "-s", pid], capture_output=True, text=True)
    line = next((x for x in done.stdout.splitlines() if x.startswith("All zones") and "Sizes:" in x), None)
    if not line:
        sys.exit(f"heap could not read Herdr ({pid}): {done.stderr.strip()[:300]}")
    unit = {"": 1, "KB": 1024, "MB": MB}
    sizes = {int(float(n) * unit[u]): int(c) for n, u, c in re.findall(r"([\d.]+)(KB|MB|)\[(\d+)\]", line)}
    return sizes, re.search(r"Physical footprint:\s+(\S+)", done.stdout).group(1)


def report(pid, base):
    sizes, footprint = blocks(pid)
    # The engine counts 8 bytes more for each block.
    used = sum(s * n for s, n in sizes.items() if s <= 12288) + 8 * sum(sizes.values())
    used = min(POOL, max(0, round(used / MB) - OWN))
    copies = min(sizes.get(s, 0) for s in base["marks"])
    ours = base["with"] - base["without"] + max(0, copies - 1) * base["reload"] if copies else 0
    state = "FULL or nearly: restart Herdr" if used > 225 else "HIGH: restart Herdr soon" if used > SWEPT else "fine"
    print(f"{time.strftime('%T')}  mods' pool about {used} of {POOL} MB ({state})  |  Silk Roads: {copies} "
          f"cop{'y' if copies == 1 else 'ies'} loaded, {ours:.0f} MB at rest  |  all of Herdr {footprint}", flush=True)


def share():
    home = Path(tempfile.mkdtemp(prefix="hmem-", dir="/tmp"))
    app, log = home / ".config/herdr-app", home / "app.log"
    env = {"HOME": str(home), "HERDR_APP_HOME": str(app), "XDG_CONFIG_HOME": str(home / ".config"),
           "XDG_STATE_HOME": str(home / ".local/state"), "HERDR_APP_NO_SOUND": "1", "HERDR_APP_NO_UPDATE": "1",
           "HERDR_TELEMETRY": "0", "HERDR_APP_LOG": "info"}
    # A Herdr terminal's own HC_ variables point at the open window's core, which must not be the one stopped below.
    clean = {k: v for k, v in os.environ.items() if not k.startswith(("HC_", "HERDR_"))}
    run = lambda *args: subprocess.run(args, capture_output=True, text=True, env={**clean, **env})
    others = set(windows())

    def close():
        if set(windows()) - others:
            run("herdr-app", "do", "app.quit")
            for _ in range(20):
                if not set(windows()) - others:
                    return
                time.sleep(0.25)
            raise RuntimeError("the second Herdr did not close")

    def show(layout):
        close()
        (app / "shared.json").write_text(json.dumps({"layout": layout}))
        log.write_text("")
        flags = [x for k, v in env.items() for x in ("--env", f"{k}={v}")]
        subprocess.run(["open", "-g", "-n", "-a", APP, "--stdout", str(log), "--stderr", str(log), *flags], check=True)
        time.sleep(5)
        return blocks(mine())[1]

    def mine():
        found = set(windows()) - others
        if len(found) != 1:
            raise RuntimeError(f"expected one second Herdr, found {len(found)}")
        return found.pop()

    def read():
        seen = log.read_text().count("POOL ")
        for _ in range(60):
            time.sleep(0.25)
            found = re.findall(r"POOL ([\d.]+) MB", log.read_text())
            if len(found) >= seen + 2:
                return float(found[-1]), blocks(mine())[0]
        raise RuntimeError("the second Herdr gave no reading:\n" + log.read_text()[-600:])

    try:
        shutil.copytree(MOD, app / "mods/silk-road", ignore=shutil.ignore_patterns("tools", "__pycache__"))
        shutil.copytree(HERDR / "themes", app / "themes")
        (app / "mods/pool-probe").mkdir()
        (app / "mods/pool-probe/mod.json").write_text('{ "place": "none" }')
        (app / "mods/pool-probe/main.js").write_text(PROBE)
        (app / "layouts").mkdir()
        ours = (HERDR / "layouts/silk-road.json").read_text().replace('"workspace-status"', '"pool-probe"')
        (app / "layouts/silk-road.json").write_text(ours)
        (app / "layouts/without.json").write_text(ours.replace('"mod": "silk-road"', '"mod": "toast"'))
        app_without = show("without")
        without, none = read()
        app_with = show("silk-road")
        with_, one = read()
        for i in range(RELOADS):
            with open(app / "mods/silk-road/main.js", "a") as f:
                f.write(f"// {i}\n")
            time.sleep(1.5)
        after, many = read()
    finally:
        close()
        run("hc", "server", "stop")
        shutil.rmtree(home, ignore_errors=True)
    marks = [s for s in many if s > 65536 and none.get(s, 0) == 0 and one.get(s, 0) == 1 and many[s] == 1 + RELOADS]
    if not marks:
        sys.exit("no block size counts the copies of the mod: run it again")
    base = {"without": round(without, 1), "with": round(with_, 1), "reload": round((after - with_) / RELOADS, 1),
            "marks": sorted(marks)}
    BASELINE.write_text(json.dumps(base) + "\n")
    print(f"Fresh window without The Silk Roads: {base['without']} of {POOL} MB\n"
          f"Fresh window with it:                {base['with']} MB, so {base['with'] - base['without']:.1f} MB is ours\n"
          f"Each reload of the mod adds:         {base['reload']} MB\n"
          f"All of Herdr, pictures included:     {app_without} without it, {app_with} with it")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--watch", type=float, metavar="SECONDS")
    ap.add_argument("--share", action="store_true")
    args = ap.parse_args()
    if args.share:
        return share()
    if not BASELINE.exists():
        sys.exit("Run it once with --share first.")
    base, pids = json.loads(BASELINE.read_text()), windows()
    if not pids:
        sys.exit("Herdr is not open.")
    try:
        while True:
            for pid in pids:
                report(pid, base)
            if not args.watch:
                break
            time.sleep(max(5, args.watch))
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
