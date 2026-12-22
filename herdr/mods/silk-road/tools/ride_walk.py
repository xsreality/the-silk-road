"""Ride Along's walkers and camp: rigged models posed and rendered by Blender (tools/ride_blender.py), shaded here into
pixel art.

Run from the mod directory with python3 tools/ride_walk.py [--passes DIR] [NAME ...], a name being a walker or a camp
piece. Blender must be on the PATH or in /Applications. With --passes, renders already in DIR are reused. It writes
art/ride/walk-*.png, art/ride/camp-*.png and ride-walk.js."""
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import binary_dilation, gaussian_filter, median_filter

import ride_scenery
import ride_strips

MOD = Path(__file__).resolve().parents[1]
OUT = MOD / "art" / "ride"
FRAMES = 12
# Ride units for each pixel of a sprite.
UNIT = 0.6
WALKERS = ["camel-lead", "camel-rider", "camel-pack", "horse-lead", "horse-rider", "horse-pack", "guide", "monk", "wagon", "skiff", "camel-bare", "horse-bare"]
# Riders in the looks of tools/ride_blender.py LOOKS, one look to each agent.
WALKERS += [f"{kind}-rider-v{i}" for kind in ("camel", "horse") for i in range(1, 6)]
# Sunlight thresholds between the five light steps, and each step's brightness and tint: cool shadows, warm light.
STEPS = [0.05, 0.28, 0.6, 0.88]
SHADE = np.array([0.36, 0.56, 0.78, 1.0, 1.16])
TINT = np.array([[0.8, 0.76, 1.12], [0.87, 0.84, 1.07], [0.96, 0.94, 1.01], [1, 1, 1], [1.05, 1.0, 0.88]])
LINE = np.array([0.3, 0.24, 0.32])
# Sunlight over which a camel's hair is in the sun.
HAIR_LIT = 0.26
# Camp pieces. Animals and people are saved facing right (-r) and left; the hearth becomes two frames of fire.
CAMP = ["camp-camel", "camp-camel-lead", "camp-horse", "camp-horse-lead", "camp-sitter", "camp-sitter-lute", "camp-sitter-tea",
        "camp-sitter-monk", "camp-tent", "camp-yurt", "camp-bags", "camp-rug", "camp-pot", "camp-hearth", "camp-lantern",
        "ship-sail", "ship-anchored", "stand-idle", "stand-wave", "stand-reach"]
FACING = ("camp-camel", "camp-horse", "camp-sitter", "stand-")
# Lantern glass and the like keep their colour whatever the light.
GLOW = np.array([0xff, 0xd3, 0x6b]) / 255


def blender():
    for path in (shutil.which("blender"), "/Applications/Blender.app/Contents/MacOS/Blender"):
        if path and Path(path).exists():
            return path
    sys.exit("Blender not found: install it with brew install --cask blender")


def render(where, names):
    subprocess.run([blender(), "-b", "--factory-startup", "-P", str(MOD / "tools" / "ride_blender.py"), "--", str(where), *names],
                   check=True, stdout=subprocess.DEVNULL)


def picture(d, i, kind):
    im = Image.open(d / f"{i:02}-{kind}.png")
    return np.asarray(im).astype(float) / (65535 if im.mode.startswith("I") else 255)


def linear(c):
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def srgb(c):
    c = np.clip(c, 0, 1)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)


def neighbours(a):
    return [np.roll(a, step, axis) for axis in (0, 1) for step in (1, -1)]


def shade(d, i):
    """One frame as pixel art: stepped light, far parts a step darker, lines where parts overlap, a coloured outline."""
    albedo, sun, z = picture(d, i, "albedo"), picture(d, i, "sunlit"), picture(d, i, "depth")
    inside = albedo[..., 3] > 0.5
    light = linear(sun[..., 0])
    level = np.digitize(light, STEPS)
    hair = np.zeros_like(inside)
    if (d / f"{i:02}-hair.png").exists():
        # A camel is lit in broad planes: speckles of shadow are smoothed off its hide, and its hair takes the light that
        # falls around it, as its locks carry their own light and shade.
        hair = inside & (picture(d, i, "hair")[..., 0] > 0.5)
        around = gaussian_filter(light * hair, 5) / np.maximum(gaussian_filter(hair * 1.0, 5), 1e-6)
        level = np.where(hair, 2 + (around > HAIR_LIT), median_filter(level, 5))
    far = inside & (z > np.median(z[inside]) + 0.03)
    level = np.where(far, np.maximum(level - 1, 0), level)
    # The sun catches the top edge of everything it lights.
    rim = inside & ~np.roll(inside, 1, 0)
    level = np.where(rim & (level >= 2), 4, level)
    lit = srgb(linear(albedo[..., :3]) * SHADE[level][..., None] * TINT[level])
    glow = inside & (np.abs(albedo[..., :3] - GLOW).max(axis=-1) < 0.02)
    lit[glow] = albedo[glow, :3]
    behind = np.zeros_like(inside)
    for zz, near, strand in zip(neighbours(z), neighbours(inside), neighbours(hair)):
        behind |= inside & near & (z - zz > 0.05) & ~(hair & strand)
    lit[behind] *= 0.62
    ring = binary_dilation(inside) & ~inside
    total, count = np.zeros(lit.shape), np.zeros(inside.shape)
    for c, near in zip(neighbours(lit * inside[..., None]), neighbours(inside)):
        total += c
        count += near
    out = np.zeros((*inside.shape, 4))
    out[..., :3] = lit
    out[ring, :3] = total[ring] / np.maximum(count[ring], 1)[:, None] * LINE
    out[..., 3] = inside | ring
    return (out * 255).round().astype(np.uint8)


def walker(d, name):
    points = json.loads((d / "points.json").read_text())
    frames = len(points["frames"]) - 1
    pictures = [shade(d, i) for i in range(frames + 1)]
    seen = np.any([p[..., 3] > 0 for p in pictures], axis=0)
    rows, cols = np.nonzero(seen)
    y0, y1, x0, x1 = rows.min(), rows.max() + 1, cols.min(), cols.max() + 1
    for old in [*OUT.glob(f"walk-{name}-[0-9]*.png"), *OUT.glob(f"walk-{name}-still*.png")]:
        old.unlink()
    for f, p in zip([*range(frames), "still"], pictures):
        im = Image.fromarray(p[y0:y1, x0:x1])
        im.save(OUT / f"walk-{name}-{f}.png")
        im.transpose(Image.Transpose.FLIP_LEFT_RIGHT).save(OUT / f"walk-{name}-{f}-l.png")
    walking = points["frames"][:frames]
    mean = lambda k: [round((np.mean([f[k][0] for f in walking]) - x0) * UNIT, 2),
                      round(max(0, np.mean([f[k][1] for f in walking]) - y0) * UNIT, 2)]
    return {"w": round((x1 - x0) * UNIT, 2), "h": round((y1 - y0) * UNIT, 2),
            "ox": round((points["frames"][frames]["back"][0] - x0) * UNIT, 2), "oy": round((y1 - 1 - y0) * UNIT, 2),
            **{k: mean(k) for k in ("head", "tail", "pole", "top")}, "stride": round(points["stride"] * UNIT, 3),
            **({"frames": frames} if frames != FRAMES else {})}


def flames(base, k):
    """The hearth with fire over it, two pixels of air a side: a white-hot core, orange tongues, red tips."""
    h, w = base.shape[:2]
    tall = 24
    out = np.zeros((h + tall, w, 4), np.uint8)
    out[tall:] = base
    rng = np.random.default_rng(k)
    mid, half = w / 2, w * 0.2
    colours = np.array([[255, 246, 196], [255, 206, 92], [244, 134, 46], [200, 68, 40], [130, 36, 32]])
    for x in range(int(mid - half), int(mid + half) + 1):
        u = abs(x - mid) / half
        top = (1 - u * u) * tall * rng.uniform(0.55, 1.0) + (4 if k else 0) * np.sin(x * 1.3 + k)
        for y in range(int(max(0, top))):
            t = y / max(top, 1)
            c = colours[min(4, int(t * 3 + u * 2))]
            out[tall + int(h * 0.55) - y, x] = (*c, 255)
    return out


def piece(d):
    p = shade(d, 0)
    rows, cols = np.nonzero(p[..., 3])
    return p[rows.min():rows.max() + 1, cols.min():cols.max() + 1]


def save_piece(name, p):
    im = Image.fromarray(p)
    if name.startswith(FACING):
        im.save(OUT / f"{name}-r.png")
        im.transpose(Image.Transpose.FLIP_LEFT_RIGHT).save(OUT / f"{name}.png")
    else:
        im.save(OUT / f"{name}.png")
    return [round(p.shape[1] * UNIT, 2), round(p.shape[0] * UNIT, 2)]


def index(walk=None, camp=None):
    """ride-walk.js keeps what was built before for whatever is not rebuilt now."""
    path = MOD / "ride-walk.js"
    was = {"WALK": {}, "CAMP": {}}
    if path.exists():
        for line in path.read_text().splitlines():
            for key in was:
                if line.startswith(f"export const {key} = "):
                    was[key] = json.loads(line[len(f"export const {key} = "):-1])
    walk = {**was["WALK"], **(walk or {})}
    camp = {**was["CAMP"], **(camp or {})}
    path.write_text(
        "// Generated by tools/ride_walk.py. Sizes and points in ride units: ox, oy is where the walker stands,\n"
        "// stride how far it moves over a planted foot in one cycle. CAMP holds each camp piece's width and height.\n"
        f"export const FRAMES = {FRAMES};\nexport const WALK = {json.dumps({k: walk[k] for k in WALKERS if k in walk})};\n"
        f"export const CAMP = {json.dumps({k: camp[k] for k in sorted(camp)})};\n")


def build(names=None, passes=None):
    names = names or WALKERS + CAMP
    with tempfile.TemporaryDirectory() as scratch:
        where = Path(passes or scratch)
        missing = [n for n in names if not (where / n / "points.json").exists()]
        if missing:
            render(where, missing)
        walk, camp = {}, {}
        for name in names:
            if name in WALKERS:
                walk[name] = walker(where / name, name)
            elif name == "camp-hearth":
                base = piece(where / name)
                for k in range(2):
                    camp["camp-fire"] = save_piece(f"camp-fire-{k}", flames(base, k))
            else:
                camp[name] = save_piece(name, piece(where / name))
    index(walk, camp)
    ride_scenery.clean()
    ride_strips.pack()


if __name__ == "__main__":
    args = sys.argv[1:]
    passes = None
    if "--passes" in args:
        at = args.index("--passes")
        passes = args[at + 1]
        del args[at:at + 2]
    build(args or None, passes)
