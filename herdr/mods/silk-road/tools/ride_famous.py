"""The famous travellers of Ride Along as pixel art: each posed and rendered by Blender (tools/ride_famous_blender.py),
shaded here as the walkers are (tools/ride_walk.py).

Run from the mod directory with python3 tools/ride_famous.py [--passes DIR] [KEY ...]. With --passes, renders already
in DIR are reused. It writes art/ride/famous-*.png and ride-famous-art.js."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ride_walk
import ride_strips
from ride_walk import FRAMES, UNIT, OUT, MOD, shade, blender

# Who rides and who walks, with their companions: id, name, units behind (+) or ahead (-) of the traveller.
TRAVELLERS = {
    "zhangqian": (True, [("ganfu", "Ganfu", -40)]),
    "ganying": (True, []),
    "faxian": (False, []),
    "kumarajiva": (False, []),
    "xuanzang": (False, [("horse", "his old horse", 46)]),
    "silkmonks": (False, [("brother", "the second monk", 24)]),
    "silkprincess": (True, []),
    "miwnay": (True, [("shayn", "Shayn", -46)]),
    "duhuan": (True, []),
    "marcopolo": (True, []),
    "barsauma": (False, [("markos", "Markos", 22)]),
    "ibnbattuta": (True, []),
    "alexander": (True, []),
    "stein": (True, [("dash", "Dash", -38)]),
    "wangxuance": (True, [("escort", "his escort", 62)]),
    "wencheng": (True, [("bearer", "the bearer of the Jowo", 46), ("maid", "her attendant", -44)]),
    "yijing": (False, []),
}
POSES = {"walk": FRAMES, "greet": 4, "farewell": 2, "glance": 1, "sit": 2}


def render(where, keys):
    subprocess.run([blender(), "-b", "--factory-startup", "--python-exit-code", "1", "-P", str(MOD / "tools" / "ride_famous_blender.py"), "--", str(where), *keys],
                   check=True, stdout=subprocess.DEVNULL)


def save(p, name):
    """Clear pixels take the colour of the nearest visible one, as ride_scenery.clean does, so scaling leaves no dark rim."""
    p = p.copy()
    clear = p[..., 3] == 0
    if clear.any() and not clear.all():
        _, (iy, ix) = distance_transform_edt(clear, return_indices=True)
        p[clear, :3] = p[iy, ix, :3][clear]
    # A palette of 255 colours keeps the files a third of the size, with little change to the shading.
    im = Image.fromarray(p).quantize(255, method=Image.Quantize.FASTOCTREE)
    im.save(OUT / f"{name}.png", optimize=True)
    im.transpose(Image.Transpose.FLIP_LEFT_RIGHT).save(OUT / f"{name}-l.png", optimize=True)


def sheet(d, name, files):
    """Shade every frame of one shoot, crop them all to the box that holds them, save each under files[label]."""
    labels = json.loads((d / "poses.json").read_text())
    pictures = [shade(d, i) for i in range(len(labels))]
    seen = np.any([p[..., 3] > 0 for p in pictures], axis=0)
    rows, cols = np.nonzero(seen)
    y0, y1, x0, x1 = rows.min(), rows.max() + 1, cols.min(), cols.max() + 1
    for label, p in zip(labels, pictures):
        if label in files:
            save(np.ascontiguousarray(p[y0:y1, x0:x1]), files[label])
    points = json.loads((d / "points.json").read_text())
    frames = dict(zip(labels, points["frames"]))
    walking = [frames[l] for l in labels if l.startswith("walk-")] or [frames[labels[0]]]
    rest = frames.get("still") or frames[labels[0]]
    mean = lambda k: [round((np.mean([f[k][0] for f in walking]) - x0) * UNIT, 2),
                      round(max(0, np.mean([f[k][1] for f in walking]) - y0) * UNIT, 2)]
    box = {"w": round((x1 - x0) * UNIT, 2), "h": round((y1 - y0) * UNIT, 2),
           "ox": round((rest["back"][0] - x0) * UNIT, 2), "oy": round((y1 - 1 - y0) * UNIT, 2)}
    return box, mean, round(points["stride"] * UNIT, 3)


def walk_frames(d):
    return sum(label.startswith("walk-") for label in json.loads((d / "poses.json").read_text()))


def traveller(where, key):
    mounted, companions = TRAVELLERS[key]
    for old in OUT.glob(f"famous-{key}-*.png"):
        old.unlink()
    n = walk_frames(where / key)
    files = {f"walk-{i}": f"famous-{key}-{i}" for i in range(n)}
    files.update({"still": f"famous-{key}-still", "glance": f"famous-{key}-glance"})
    files.update({f"greet-{k}": f"famous-{key}-greet-{k}" for k in range(4)})
    files.update({f"farewell-{k}": f"famous-{key}-farewell-{k}" for k in range(2)})
    box, mean, stride = sheet(where / key, key, files)
    sit, _, _ = sheet(where / f"{key}-sit", key, {f"sit-{k}": f"famous-{key}-sit-{k}" for k in range(2)})
    entry = {**box, "head": mean("head"), "top": mean("top"), "stride": stride, "mounted": mounted,
             **({"frames": n} if n != FRAMES else {}), "poses": {**POSES, "walk": n, **({"mount": 1} if mounted else {})}, "sit": sit}
    if mounted:
        entry["mount"], _, _ = sheet(where / f"{key}-mount", key, {"mount": f"famous-{key}-mount"})
    entry["companions"] = []
    for cid, name, offset in companions:
        base = f"famous-{key}-{cid}"
        d = where / f"{key}-{cid}"
        cn = walk_frames(d)
        files = {f"walk-{i}": f"{base}-{i}" for i in range(cn)}
        files["still"] = f"{base}-still"
        labels = json.loads((d / "poses.json").read_text())
        if "sit-0" in labels:
            files.update({f"sit-{k}": f"{base}-sit-{k}" for k in range(2)})
            box, cmean, cstride = sheet(d, base, files)
            csit = box
        else:
            box, cmean, cstride = sheet(d, base, files)
            csit, _, _ = sheet(where / f"{key}-{cid}-sit", base, {f"sit-{k}": f"{base}-sit-{k}" for k in range(2)})
        entry["companions"].append({"id": cid, "name": name, **box, "top": cmean("top"), "stride": cstride, "offset": offset,
                                    **({"frames": cn} if cn != FRAMES else {}), "sit": csit})
    return entry


def index(entries):
    path = MOD / "ride-famous-art.js"
    was = {}
    if path.exists():
        line = next((l for l in path.read_text().splitlines() if l.startswith("export const FAMOUS_ART = ")), None)
        if line:
            was = json.loads(line[len("export const FAMOUS_ART = "):-1])
    every = {**was, **entries}
    path.write_text(
        "// Generated by tools/ride_famous.py. Sizes and points in ride units, as in ride-walk.js: ox, oy is where the\n"
        "// traveller stands, head the mount's head or the walker's hand, top just above the head, stride the ground one\n"
        "// walk cycle covers. sit and mount are the boxes of the camp pictures; a companion's offset is in units behind.\n"
        f"export const FAMOUS_ART = {json.dumps({k: every[k] for k in TRAVELLERS if k in every})};\n")


def build(keys=None, passes=None):
    keys = keys or list(TRAVELLERS)
    with tempfile.TemporaryDirectory() as scratch:
        where = Path(passes or scratch)
        missing = [k for k in keys if not (where / k / "points.json").exists()]
        if missing:
            render(where, missing)
        index({k: traveller(where, k) for k in keys})
    ride_strips.pack()


if __name__ == "__main__":
    args = sys.argv[1:]
    passes = None
    if "--passes" in args:
        at = args.index("--passes")
        passes = args[at + 1]
        del args[at:at + 2]
    build(args or None, passes)
