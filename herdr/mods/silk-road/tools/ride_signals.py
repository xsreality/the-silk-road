"""What Ride Along shows of other machines and spaces: the small beacon tower from the road, its fire (red when a helper
needs you), its smoke by day, and the red smoke of another party that needs you, over the horizon.

Run from the mod directory with python3 tools/ride_signals.py. It writes art/ride/watch-*.png and ride-signals-art.js.
"""
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image

import beacon
import hd
import ride_strips
from hd import hash3, noise3
from ride_landmarks import SS, elevation
from ride_shade import silhouette

MOD = Path(__file__).resolve().parents[1]
RIDE = MOD / "art" / "ride"
PX = 3  # pixels to a unit of the ride's picture
TALL = 58  # the tower's height in units
beacon.FLAMES["alarm"] = "#5e0d14 #97151b #cf2a26 #f24c34 #ff8257 #ffbd92 #fff0e2"
SMOKE = {"pale": "#6f6a78 #8f8994 #aea7ac #cbc3c1 #e2dad3 #f4eee6", "red": "#4a1420 #74202a #9e2c2a #c44332 #e06a48 #f39a70"}
SW, SH, SN = 108, 216, 8


def tower():
    model = beacon.relay()
    vol, mats, marks = model
    day, winter, lamps = elevation(vol, mats, "relay")
    x0, y0, x1, y1 = Image.fromarray(day).getbbox()
    k = TALL * PX / (y1 - y0)
    size = (round((x1 - x0) * k), TALL * PX)
    for suffix, px in (("", day), ("-snow", winter), ("-lit", lamps)):
        im = Image.fromarray(px[y0:y1, x0:x1]).resize(size, Image.Resampling.LANCZOS)
        a = np.asarray(im).copy()
        a[..., 3] = np.where(a[..., 3] > 110, 255, 0) if suffix != "-lit" else a[..., 3]
        im = Image.fromarray(a)
        if suffix != "-lit":
            im = im.quantize(96, dither=Image.Dither.NONE)
        im.save(RIDE / f"watch-tower{suffix}.png", optimize=True)
        if suffix != "-lit":
            dark, levels = silhouette(im)
            dark.save(RIDE / "shade" / f"watch-tower{suffix}.png", optimize=True, transparency=levels)
    # Where the fire burns: straight above the middle of the deck, as elevation() leans the model.
    x, y, z = marks["fire"][0]
    X, Y, Z = vol.X, vol.Y, vol.Z
    u = (x - vol.ox) + (Y - (y - vol.oy)) * 0 + (Y - (y - vol.oy)) * 0.19
    v = Z - z + (y - vol.oy) * 0.085
    return {"w": round(size[0] / PX, 1), "h": TALL, "fx": round((u * SS - x0) * k / PX, 1), "fy": round((v * SS - y0) * k / PX, 1)}


def smoke(kind, frame):
    """A column of billows that swells, leans with the wind and thins out as it climbs, in a loop of SN frames."""
    ramp = np.array([list(bytes.fromhex(c[1:])) for c in SMOKE[kind].split()])
    ys, xs = np.mgrid[:SH, :SW].astype(float)
    # The edges of the billows are ragged, and the raggedness climbs with them.
    n, turn = 26, 5
    climb = frame / SN * turn / n * (SH - 30)
    span = turn / n * (SH - 30)
    rag = np.array([[noise3(x, (y + climb) % span, 0, 6, 9) for x in range(SW)] for y in range(SH)]) - 0.5
    best, tone, old = np.full((SH, SW), -1.0), np.zeros((SH, SW)), np.zeros((SH, SW))
    for i in range(-turn, n):
        age = (i + frame / SN * turn) / n
        if not 0 <= age < 1:
            continue
        # The loop carries each billow to the place of the one turn ahead, so those share their shape.
        roll = lambda k: hash3(i % turn, k, 3, 91)
        cy = SH - 5 - age * (SH - 30)
        cx = 26 + 40 * age ** 1.4 + (roll(0) - 0.5) * (5 + 22 * age)
        size = (4.5 + 19 * age ** 0.8) * (0.72 + 0.6 * roll(1))
        for q in range(5):
            a, far = roll(10 + q) * 6.283, 0.35 + 0.5 * roll(20 + q)
            r = size * (0.42 + 0.34 * roll(30 + q))
            px, py = (xs - cx - math.cos(a) * far * size) / r, (ys - cy - math.sin(a) * far * size * 0.8) / r
            d = px * px + py * py + rag * 0.8
            h = np.sqrt(np.clip(1 - d, 0, 1)) * (0.6 + 0.4 * roll(40 + q)) + (0.5 - far) * 0.2
            take = (d < 1) & (h > best)
            best, old = np.where(take, h, best), np.where(take, age, old)
            tone = np.where(take, 2.3 - py * 1.7 + px * 1.3 + rag * 1.2 + age * 0.7, tone)
    bayer = np.tile((np.array(hd.BAYER) + 0.5) / 16, (SH // 4 + 1, SW // 4 + 1))[:SH, :SW]
    out = np.zeros((SH, SW, 4), np.uint8)
    out[..., :3] = ramp[np.clip(tone + (bayer - 0.5) * 0.8, 0, 5).astype(int)]
    fade = np.clip((1 - old) / 0.62, 0, 1) ** 1.2 * np.clip(best * 2.4 + 0.45, 0, 1)
    out[..., 3] = np.where(best > -1, np.round(fade * 8) / 8 * 255, 0).astype(np.uint8)
    return out


def glow(rgb):
    n = 96
    y, x = np.mgrid[:n, :n]
    far = np.hypot(x - n / 2 + 0.5, y - n / 2 + 0.5) / (n / 2)
    level = np.clip(1 - far, 0, 1) ** 1.6
    out = np.zeros((n, n, 4), np.uint8)
    out[..., :3] = rgb
    out[..., 3] = (np.floor(level * 10 + (np.array(hd.BAYER)[y // 2 % 4, x // 2 % 4] + 0.5) / 16) / 10 * 200).astype(np.uint8)
    return out


def build():
    marks = tower()
    for kind in ("fire", "alarm"):
        for pose in range(4):
            Image.fromarray(beacon.flame(kind, pose)).save(RIDE / f"watch-{kind}-{pose}.png")
    for kind in SMOKE:
        for frame in range(SN):
            Image.fromarray(smoke(kind, frame)).save(RIDE / f"watch-smoke-{kind}-{frame}.png")
    for name, rgb in (("fire", (255, 158, 64)), ("alarm", (255, 74, 48))):
        Image.fromarray(glow(rgb)).save(RIDE / f"watch-glow-{name}.png", optimize=True)
    ride_strips.pack()
    (MOD / "ride-signals-art.js").write_text("// Generated by tools/ride_signals.py. In units of the ride's picture: the tower and where its fire burns, a flame and a\n"
        "// column of smoke, with the number of frames of each.\n"
        f"export const TOWER = {json.dumps(marks)};\n"
        f"export const FIRE = {json.dumps({'w': beacon.FW, 'h': beacon.FH, 'ax': round(beacon.FW * 0.44, 1), 'n': 4})};\n"
        f"export const SMOKE = {json.dumps({'w': SW // PX, 'h': SH // PX, 'ax': round(26 / PX, 1), 'n': SN})};\n")


if __name__ == "__main__":
    build()
