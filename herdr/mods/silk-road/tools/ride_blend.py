"""The ground between Ride Along's planes, art/ride/blend-*.png, one for each kind of valley: the fields turning into the
road's verge, and the verge turning into the dark bank in front. ride.js draws it in thin rows, each a little faster than
the one above, so it holds only low streaks: anything tall would be torn.

Run from the mod directory with python3 tools/ride_blend.py after ride_scenery.py, ride_valleys.py, build_ride.py,
ride_coast.py or ride_lake.py, then ride_hem.py."""
import numpy as np
from PIL import Image

from ride_hem import RIDE
from ride_scenery import W, H, bayer, noise

# The rows of each change, as MEET and BANK in ride.js, and how many times the picture goes round, as its BLEND.
MEET, BANK, ROUND = (115, 127), (158, 170), 3
# The road's first rows have gaps, so the first change goes on this far under them.
UNDER = 2
# Lands whose fields end in water, so only the bank is drawn.
SHORED = {"coast", "lagoon", "lake-issyk"}


def road_of(valley):
    if valley.startswith("persia-"):
        return valley.rsplit("-", 1)[0]
    if valley.startswith("lake-"):
        return "lake-ice" if valley.endswith("-ice") else "lake"
    return valley.split("-")[0]


def load(name):
    im = Image.open(RIDE / f"{name}.png").convert("RGBA")
    if im.width > 2 * W:
        # A modelled valley has bare soil, clear of its streams and plants, from row 120 down.
        a = np.asarray(im.crop((2, 2, 2 * W + 2, 2 * H + 2)).resize((W, H), Image.Resampling.NEAREST)).copy()
        a[MEET[0] - 2:MEET[1] + 1] = a[140:140 + MEET[1] + 3 - MEET[0]]
        return a
    return np.asarray(im.crop((1, 1, W + 1, H + 1)) if im.width > W else im)


def ground(row, rng):
    """A row of bare ground in the colours that make up most of this one, in low streaks: no tree, rock or tuft."""
    row = row[row[:, 3] == 255][:, :3]
    colours, n = np.unique(row, axis=0, return_counts=True)
    keep = n >= n.max() * 0.2
    colours, n = colours[keep].astype(float), n[keep]
    order = np.argsort(colours.sum(1))
    colours, share = colours[order], np.cumsum(n[order]) / n.sum()
    level = noise((1, W), (1, 26), int(rng.integers(1e6)))[0] + 0.5 * noise((1, W), (1, 5), int(rng.integers(1e6)))[0]
    rank = np.argsort(np.argsort(level)) / W
    return colours[np.searchsorted(share, rank, side="right").clip(0, len(colours) - 1)]


def change(out, rows, above, below, seed):
    """Fill the rows with one ground giving way to another: more of the second in each row, and each nearer the other's
    colour the closer they meet."""
    rng = np.random.default_rng(seed)
    top, bottom = rows
    a = np.stack([ground(above(y), rng) for y in range(top, bottom)])
    b = np.stack([ground(below(y), rng) for y in range(top, bottom)])
    w = ((np.arange(bottom - top) + 0.5) / (bottom - top))[:, None]
    ma, mb = a[:4].mean((0, 1)), b[-4:].mean((0, 1))
    a, b = a + (mb - ma) * (w * 0.7)[..., None], b + (ma - mb) * ((1 - w) * 0.7)[..., None]
    chance = 0.5 + 0.55 * noise((bottom - top, W), (1, 22), seed + 1) + 0.5 * bayer((bottom - top, W))
    out[top:bottom, :, :3] = np.where((chance < w)[..., None], b, a)
    out[top:bottom, :, 3] = 255


def blend(valley):
    fields, road, near = load(f"valley-{valley}"), load(f"road-{road_of(valley)}"), load(f"near-{road_of(valley)}")
    out, seed = np.zeros((H, W, 4)), sum(map(ord, valley))
    if valley not in SHORED:
        first = 117 if valley.startswith("lake-") else MEET[0]
        change(out, (first, MEET[1]), lambda y: fields[y], lambda y: road[130 + y % 5], seed)
        out[MEET[1]:MEET[1] + UNDER] = out[MEET[1] - 1]
    change(out, BANK, lambda y: road[y], lambda y: near[176 + y % 3], seed + 9)
    return np.tile(out[MEET[0]:BANK[1]], (1, ROUND, 1))


if __name__ == "__main__":
    for path in sorted(RIDE.glob("valley-*.png")):
        name = path.stem.removeprefix("valley-")
        if name not in ("sea", "dunes"):
            Image.fromarray(blend(name).round().clip(0, 255).astype(np.uint8)).save(RIDE / f"blend-{name}.png")
