#!/usr/bin/env python3
"""Draws labelled preview pictures of the map: region names, then each place with its marker and label, in the
style the map uses (Palatino; navy, bronze and gold). Labels that would collide try another side, and minor ones
give way. Run after terrain.py: tools/.venv/bin/python tools/preview.py <terrain dir> <out dir>"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage

import geo
import terrain

PALATINO = "/System/Library/Fonts/Palatino.ttc"
REGULAR, ITALIC, BOLD, BOLD_ITALIC = range(4)
NAVY, BRONZE, GOLD, CREAM, INK = (28, 33, 50), (138, 106, 50), (226, 191, 106), (244, 234, 210), (22, 16, 12)

# Region names: Natural Earth's region, the name to show, and its size (0 large, 1 middle, 2 small).
REGIONS = [
    ("Tibetan Plateau", "TIBETAN PLATEAU", 0), ("Taklamakan", "TAKLAMAKAN", 0), ("Gobi Desert", "GOBI", 0),
    ("Karakum Desert", "KARAKUM", 1), ("Kyzyl Kum", "KYZYLKUM", 1), ("Thar Desert", "THAR", 1),
    ("Syrian Desert", "SYRIAN DESERT", 1), ("Dasht-e Kavir", "DASHT-E KAVIR", 2), ("Dasht-e Lut", "DASHT-E LUT", 2),
    ("Himalayas", "HIMALAYA", 0), ("Karakoram", "KARAKORAM", 1), ("Hindu Kush", "HINDU KUSH", 1),
    ("Pamir mountains", "PAMIR", 1), ("Tian Shan", "TIAN SHAN", 1), ("Kunlun Mountains", "KUNLUN", 1),
    ("Zagros Mountains", "ZAGROS", 1), ("Elburz Mountains", "ALBORZ", 2), ("Caucasus Mountains", "CAUCASUS", 1),
    ("Taurus mountains", "TAURUS", 2), ("Qilian Mountains", "QILIAN SHAN", 2), ("Anatolia", "ANATOLIA", 0),
    ("Mesopotamia", "MESOPOTAMIA", 1), ("Indo-Gangetic Plain", "GANGES PLAIN", 0), ("Sichuan Basin", "SICHUAN", 2),
    ("Loess Plateau", "LOESS PLATEAU", 2), ("Fergana Valley", "FERGHANA", 2), ("Hexi Corridor", "HEXI CORRIDOR", 2),
    ("Qaidam Basin", "QAIDAM", 2), ("Balochistan", "BALOCHISTAN", 2),
]
SEAS = [("BLACK SEA", 43.1, 34.6, 0), ("CASPIAN SEA", 41.9, 50.9, 0), ("ARAL SEA", 45.1, 59.9, 1),
        ("MEDITERRANEAN SEA", 33.4, 29.6, 0), ("PERSIAN GULF", 27.4, 51.2, 1), ("ARABIAN SEA", 22.4, 63.6, 0),
        ("BAY OF BENGAL", 21.5, 90.2, 1), ("RED SEA", 25.6, 35.9, 2), ("GULF OF OMAN", 24.6, 58.6, 2)]
PRIORITY = {"city": 1, "port": 2, "pass": 3, "ruin": 4, "town": 5, "edge": 6}


def font(style, size):
    return ImageFont.truetype(PALATINO, round(size), index=style)


def spaced(draw, xy, text, f, fill, track, anchor_mid=True):
    """Text with letters spread apart, as old maps letter their regions."""
    widths = [draw.textlength(c, font=f) for c in text]
    total = sum(widths) + track * (len(text) - 1)
    x, y = xy
    x -= total / 2 if anchor_mid else 0
    for c, w in zip(text, widths):
        draw.text((x, y), c, font=f, fill=fill)
        x += w + track
    return total


def label_point(rings, scale=0.5):
    """The point deepest inside a region: where its name sits best."""
    img = Image.new("L", (int(geo.W * scale), int(geo.H * scale)), 0)
    d = ImageDraw.Draw(img)
    for k, ring in enumerate(rings):
        x, y = geo.to_map([p[0] for p in ring], [p[1] for p in ring])
        if len(ring) >= 3:
            d.polygon(list(zip((x * scale).tolist(), (y * scale).tolist())), fill=0 if k else 255)
    a = np.asarray(img) > 0
    if not a.any():
        return None
    dist = ndimage.distance_transform_edt(a)
    y, x = np.unravel_index(np.argmax(dist), dist.shape)
    return x / scale, y / scale


class Labeller:
    def __init__(self, img, scale, net, alt):
        self.img, self.s, self.net, self.alt = img.convert("RGBA"), scale, net, alt
        self.boxes = []
        self.lift = net["lift"]

    def screen(self, x, y, z):
        return x * self.s, (y - max(z, 0) / 1000 * self.lift) * self.s

    def ground_alt(self, x, y):
        a = self.alt
        return float(a[min(a.shape[0] - 1, int(y)), min(a.shape[1] - 1, int(x))])

    def regions(self):
        layer = Image.new("RGBA", self.img.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        by = {p["name"]: p for p in geo.vectors()["regions"]}
        k = self.s / 2
        sizes = (34 * k, 26 * k, 20 * k)
        for name, text, size in REGIONS:
            if name not in by or not (pt := label_point(by[name]["rings"])):
                continue
            x, y = self.screen(pt[0], pt[1], self.ground_alt(*pt))
            f = font(ITALIC, sizes[size])
            for ox, oy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
                spaced(d, (x + ox * 1.4 * k, y + oy * 1.4 * k), text, f, (255, 246, 226, 60), sizes[size] * 0.32)
            spaced(d, (x, y), text, f, (40, 26, 16, 165), sizes[size] * 0.32)
        for text, lat, lon, size in SEAS:
            mx, my = geo.to_map(lon, lat)
            x, y = mx * self.s, my * self.s
            f = font(ITALIC, sizes[size] * 0.95)
            spaced(d, (x, y), text, f, (214, 236, 250, 150), sizes[size] * 0.38)
        self.img = Image.alpha_composite(self.img, layer)

    def free(self, box):
        x0, y0, x1, y1 = box
        if x0 < 0 or y0 < 0 or x1 > self.img.width or y1 > self.img.height:
            return False
        return all(x1 < b[0] or x0 > b[2] or y1 < b[1] or y0 > b[3] for b in self.boxes)

    def places(self):
        nodes = [(pid, n) for pid, n in self.net["nodes"].items() if n["kind"] != "waypoint"]
        nodes.sort(key=lambda t: (0 if t[1].get("home") else PRIORITY[t[1]["kind"]]))
        k = self.s / 2
        d = ImageDraw.Draw(self.img)
        marks = []
        for pid, n in nodes:
            x, y = self.screen(n["x"], n["y"], n["alt"])
            self.boxes.append((x - 7 * k, y - 7 * k, x + 7 * k, y + 7 * k))
            marks.append((pid, n, x, y))
        for pid, n, x, y in marks:
            self.marker(d, n, x, y, k)
        for pid, n, x, y in marks:
            self.label(d, n, x, y, k)

    def marker(self, d, n, x, y, k):
        kind, home = n["kind"], n.get("home")
        if home:
            r = 8 * k
            d.ellipse((x - r - 2 * k, y - r - 2 * k, x + r + 2 * k, y + r + 2 * k), fill=(0, 0, 0, 110))
            d.ellipse((x - r, y - r, x + r, y + r), fill=NAVY, outline=GOLD, width=max(2, round(2.5 * k)))
            d.regular_polygon((x, y, 4.2 * k), 4, rotation=45, fill=GOLD)
        elif kind == "city":
            r = 5.5 * k
            d.ellipse((x - r, y - r, x + r, y + r), fill=(176, 48, 30), outline=CREAM, width=max(1, round(1.6 * k)))
        elif kind == "town":
            r = 3.4 * k
            d.ellipse((x - r, y - r, x + r, y + r), fill=(40, 34, 30), outline=CREAM, width=max(1, round(1.2 * k)))
        elif kind == "pass":
            d.regular_polygon((x, y - 1 * k, 6 * k), 3, fill=(232, 224, 240), outline=INK)
        elif kind == "port":
            r = 5 * k
            d.ellipse((x - r, y - r, x + r, y + r), outline=(124, 196, 240), width=max(2, round(2 * k)), fill=(20, 40, 60))
            d.line((x, y - r * 0.6, x, y + r * 0.6), fill=(124, 196, 240), width=max(1, round(1.2 * k)))
        elif kind == "ruin":
            d.regular_polygon((x, y, 5.5 * k), 4, fill=(60, 40, 22), outline=(217, 184, 120))
        elif kind == "edge":
            east = n["x"] > geo.W / 2
            south = n["y"] > geo.H - 5
            ang = 90 if south else (0 if east else 180)
            d.regular_polygon((x, y, 7 * k), 3, rotation=ang - 90, fill=(168, 224, 160), outline=INK)

    def label(self, d, n, x, y, k):
        kind, home = n["kind"], n.get("home")
        text = n["name"]
        if home:
            f, pad, colour = font(BOLD, 21 * k), 7 * k, GOLD
        elif kind == "city":
            f, pad, colour = font(BOLD, 18 * k), 5 * k, GOLD
        else:
            f, pad = font(ITALIC, (16 if kind == "town" else 15.5) * k), 0
            colour = {"town": CREAM, "pass": (230, 222, 242), "port": (214, 236, 250), "ruin": (236, 214, 162),
                      "edge": (214, 242, 207)}[kind]
        w = d.textlength(text, font=f)
        asc, desc = f.getmetrics()
        h = asc + desc
        gap = (11 if home else 8) * k
        for dx, dy in ((gap, -h / 2), (-gap - w - 2 * pad, -h / 2), (-w / 2 - pad, -gap - h - 2 * pad),
                       (-w / 2 - pad, gap)):
            box = (x + dx, y + dy - pad / 2, x + dx + w + 2 * pad, y + dy + h + pad / 2)
            if self.free(box):
                break
        else:
            if kind in ("town", "ruin", "edge"):
                return
        self.boxes.append(box)
        bx0, by0, bx1, by1 = box
        if home or kind == "city":
            d.rounded_rectangle((bx0 + 2 * k, by0 + 2 * k, bx1 + 2 * k, by1 + 2 * k), 4 * k, fill=(0, 0, 0, 120))
            d.rounded_rectangle(box, 4 * k, fill=NAVY + (235,), outline=GOLD if home else BRONZE,
                                width=max(1, round((2 if home else 1.4) * k)))
            if home:
                i = 3 * k
                d.rounded_rectangle((bx0 + i, by0 + i, bx1 - i, by1 - i), 2.5 * k, outline=BRONZE, width=1)
            d.text((bx0 + pad, by0 + pad / 2), text, font=f, fill=colour)
        else:
            d.text((bx0, by0), text, font=f, fill=colour, stroke_width=max(2, round(2.6 * k)), stroke_fill=(18, 14, 12))

    def roads_at_sea(self):
        d = ImageDraw.Draw(self.img)
        k = self.s / 2
        for e in self.net["edges"]:
            if e["sea"]:
                pts = [self.screen(x, y, 0) for x, y, _ in e["pts"]]
                for i in range(0, len(pts) - 1, 7):
                    d.line(pts[i:i + 4], fill=(236, 246, 255, 190), width=max(1, round(1.6 * k)))


def render(base, scale, net, alt):
    lab = Labeller(base, scale, net, alt)
    lab.regions()
    lab.roads_at_sea()
    lab.places()
    return lab.img.convert("RGB")


def main():
    src = Path(sys.argv[1] if len(sys.argv) > 1 else "/tmp/silk-terrain")
    out = Path(sys.argv[2] if len(sys.argv) > 2 else Path(__file__).resolve().parent.parent / "preview")
    out.mkdir(exist_ok=True)
    net = json.loads((geo.GEO / "network.json").read_text())
    g = terrain.Ground(1)
    alt = np.maximum(g.Es, 0)
    base = Image.open(src / "terrain-summer-2x.png").convert("RGB")
    render(base.resize((geo.W, geo.H), Image.LANCZOS), 1, net, alt).save(out / "network-whole.png")
    # Close-ups from the 4× ground, labelled at 4×: what a Retina screen shows zoomed in.
    grid = json.loads((src / "ground.json").read_text())["4"]
    tw, th = round(grid["w"] * 4), round(grid["h"] * 4)
    sharp = Image.new("RGB", (geo.W * 4, geo.H * 4))
    for c in range(grid["cols"]):
        for r in range(grid["rows"]):
            sharp.paste(Image.open(src / f"ground4-summer-{c}{r}.png").convert("RGB"), (round(c * grid["w"] * 4), round(r * grid["h"] * 4)))
    big = render(sharp, 4, net, alt)
    for name, lon, lat in (("net-china-gansu", 103, 37), ("net-tarim", 84, 40), ("net-pamir-afghan", 70, 37),
                           ("net-persia-mesopotamia", 49, 34), ("net-levant-anatolia", 35, 35.5),
                           ("net-india", 81, 27.5), ("net-tibet-sichuan", 97, 31)):
        x, y = geo.to_map(lon, lat)
        x, y = int(x * 4), int(y * 4) - 240
        big.crop((x - 1400, y - 820, x + 1400, y + 820)).save(out / f"{name}.png")
    print("previews in", out)


if __name__ == "__main__":
    main()
