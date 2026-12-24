"""The silhouettes Ride Along darkens its pictures with after dark, one in art/ride/shade/ for each picture that is
drawn in front of a light.

Run from the mod directory with python3 tools/ride_shade.py after anything else that draws into art/ride/.
"""
import re
from pathlib import Path

from PIL import Image

from ride_hem import hem

ART = Path(__file__).resolve().parents[1] / "art"
OUT = ART / "ride" / "shade"
# NIGHT in ride.js.
NIGHT = (10, 16, 57)
# What is drawn behind the night veil, gives light itself, or is darkened with a plain colour.
BARE = re.compile(r"^(ridge-(?!.*-mirror-)|sky-(day|dusk|night)$|sky-fx-(stars|milkyway|moon|clouds|overcast)|sun$|wx-(bolt|meteor|campfire)"
                  r"|blend-|coast-(beam|fire)|life-(eclipse|torch|lantern)|watch-glow-|camp-fire-|.*-lit$)")
# Sprites of the map that the ride borrows.
BORROWED = re.compile(r"^(guffa|skiff|washer|felucca)-[ab](-r)?$|^tent$")


def silhouette(im):
    """Its outline in the night's colour, as a palette of the opacities it uses."""
    alpha = im.convert("RGBA").getchannel("A")
    levels = sorted(set(alpha.tobytes()))
    index = {v: i for i, v in enumerate(levels)}
    out = Image.frombytes("P", im.size, bytes(index[v] for v in alpha.tobytes()))
    out.putpalette(NIGHT * len(levels))
    return out, bytes(levels)


def build():
    hem()
    OUT.mkdir(exist_ok=True)
    pictures = [p for p in (ART / "ride").glob("*.png") if not BARE.match(p.stem)]
    pictures += [p for p in ART.glob("*.png") if BORROWED.match(p.stem)]
    for old in {p.name for p in OUT.glob("*.png")} - {p.name for p in pictures}:
        (OUT / old).unlink()
    for p in sorted(pictures):
        im, levels = silhouette(Image.open(p))
        bits = next(b for b in (1, 2, 4, 8) if len(levels) <= 2**b)
        im.save(OUT / p.name, optimize=True, transparency=levels, bits=bits)


if __name__ == "__main__":
    build()
