"""Gives each picture that Ride Along repeats, or lays against another, a hem: one more pixel on every side, going on
with the picture as its next repeat does. Herdr blends a scaled picture's outermost pixels with whatever is stored
beside it, so ride.js draws the hem and cuts it off.

ride_strips.py and ride_shade.py run it first. A picture that has its hem is left alone."""
import re
from pathlib import Path

import numpy as np
from PIL import Image

RIDE = Path(__file__).resolve().parents[1] / "art" / "ride"
REPEATS = re.compile(r"^(valley-|road-|near-|blend-|sky-(day|dusk|night)$|sky-fx-(stars|milkyway|clouds|overcast|haze|dust)$|wx-(mist|rain|snow|sand|shimmer)"
                     r"|lake-(water|ripples)-|lake-ice$|coast-surf-|town-tigris-(water|bridge|rail|bank)|town-samarkand-street-)")
# Falling rain and snow repeat down the view too.
FALLS = re.compile(r"^wx-(rain|snow)")
# The river's banks stand once each, against its water.
ONCE = re.compile(r"^town-tigris-bank")
WIDTHS = 2304, 768, 480, 340


def hem():
    for path in RIDE.glob("*.png"):
        if not REPEATS.match(path.stem):
            continue
        im = Image.open(path)
        if im.width not in WIDTHS:
            continue
        a = np.asarray(im if im.mode == "RGB" else im.convert("RGBA"))
        a = np.pad(a, ((0, 0), (1, 1), (0, 0)), "edge" if ONCE.match(path.stem) else "wrap")
        a = np.pad(a, ((1, 1), (0, 0), (0, 0)), "wrap" if FALLS.match(path.stem) else "edge")
        Image.fromarray(a).save(path, optimize=True)


if __name__ == "__main__":
    hem()
