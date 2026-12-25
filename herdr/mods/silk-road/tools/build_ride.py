"""Generate all of Ride Along's art: scenery (tools/ride_scenery.py), landmarks, walkers and camp (tools/ride_walk.py),
the desert, the sea and the coast (tools/ride_coast.py), and the lakes (tools/ride_lake.py).

Run from the mod directory with python3 tools/build_ride.py.
"""
import random
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parents[1] / "art" / "ride"
OUT.mkdir(exist_ok=True)
W, H = 768, 180
# The column of a dune-end picture that stands on the border, as in ride.js.
END = 320


SEA = "14233e 153955 1d556d 2b7484 58999c 87bbb6 f1deaa"


def bank(im, floor, crests, colors, wrap=True):
    # A long shallow windward slope and a steep lee side. The dividing
    # ridge curves down towards the viewer as the sand spills forward.
    p = ImageDraw.Draw(im)
    lit, gold, ochre, rust, edge = ["#"+v for v in colors.split()]
    for peak, rise, left, right in crests:
        for origin in (peak-W, peak, peak+W) if wrap else (peak,):
            for i in range(max(0, origin-left), min(im.width, origin+right)):
                dx = i-origin
                u = abs(dx)/(left if dx < 0 else right)
                y = floor - round(rise*(1-u)**1.55)
                if y >= floor:
                    continue
                # A dune that stands alone tapers to a point at its foot.
                foot = floor if wrap else floor-1
                p.line((i,y,i,foot), gold)
                # In cross section the shadow narrows to a sharp horn.
                for j in range(y, foot+1):
                    t = (j-floor+rise)/rise
                    divide = origin + right*(.23*np.sin(4*t)-.19*t)
                    shade = (i-divide)/right
                    if shade > 0:
                        ink = rust if shade < .21*(1-t) + .05 else ochre
                    else:
                        ink = lit if j-y < (floor-y)*.34 else gold
                    p.point((i,j), ink)
                if dx < 0:
                    p.point((i,y), edge)


def dunes():
    """Wind-shaped crests, shaded slip faces and ripples. Wrap each plane at W."""
    rng = random.Random(147)
    x = np.arange(W)
    angle = x * (2*np.pi / W)

    valley = Image.new("RGBA", (W,H))
    p = ImageDraw.Draw(valley)
    for i, y in enumerate(79+3*np.sin(9*angle)+2*np.sin(17*angle)):
        p.line((i,int(y),i,H), "#efb477")
    bank(valley, 89, [(i, rng.randrange(9,24), 95, 55) for i in range(0,W,64)],
         "ffd491 f5bd78 e59c68 d48c65 ffe1a0")
    bank(valley, 109, [(42,33,133,67),(184,48,173,92),(336,28,173,78),
                       (496,35,180,69),(645,56,208,112),(758,32,115,82)],
         "ffda89 f7b660 dc874e b95c40 fff0ae")
    bank(valley, 126, [(80,31,162,94),(240,24,150,82),(399,38,194,81),
                       (532,25,130,67),(716,43,201,87)],
         "ffcf75 f6aa50 d57539 a94d36 ffe49b")
    valley.save(OUT/"valley-dunes.png")

    road = Image.new("RGBA", (W,H))
    p = ImageDraw.Draw(road)
    for i, top in enumerate(121+3*np.sin(3*angle)+2*np.cos(5*angle)):
        p.line((i,int(top),i,H), "#f6b55e")
        p.line((i,int(top),i,int(top)+2), "#ffcd76")
        p.line((i,round(138+3*np.cos(angle[i]*4)),i,H), "#ffca77")
    for _ in range(260):
        a, b = rng.randrange(W), rng.randrange(128,159)
        for i in range(rng.randrange(3,24)):
            p.point(((a+i)%W,b+round(1.3*np.sin((a+i)*.04+b))), "#e99b4d" if b < 138 else "#f5b25d")
    road.save(OUT/"road-dunes.png")

    near = Image.new("RGBA", (W,H))
    p = ImageDraw.Draw(near)
    for i, top in enumerate(158+3*np.sin(3*angle)+2*np.sin(5*angle)):
        p.line((i,int(top),i,H), "#e58a42")
    bank(near, 180, [(70,25,150,85),(273,17,210,119),(472,28,180,92),(675,23,180,89)],
         "ffbf61 eb8c3d bf592f 8d3e35 ffd47a")
    for j in range(6):
        for i, y in enumerate(160+4*j+3*np.sin(3*angle+j*.24)+1.4*np.sin(8*angle)):
            if np.sin(angle[i]*6+j*.4) > -.15:
                p.point((i,round(y)), "#cf6f37")
    near.save(OUT/"near-dunes.png")


def dune_ends():
    """The last of the sand where the dunes meet other land, one picture for each plane, drawn over the cut in it:
    a dune that slopes to the ground either way, sand that thins out over the road, and a low dune in the bank.
    Each hides its whole plane at its column END."""
    w = 2*END
    rng = np.random.default_rng(311)
    x = np.arange(w)
    blur = lambda low, high, step: np.interp(x, np.arange(0, w+step, step), rng.uniform(low, high, len(range(0, w+step, step))))

    def sheet(rows, reach, ink, grain, arch=0):
        # Each row runs out in streaks of its own length, none so short that it shows as a dot.
        out = np.zeros((H, w, 4), np.uint8)
        tongue = np.convolve(rng.uniform(-95, 95, H + 8), np.ones(5)/5, "same")
        for y in range(*rows):
            on = 1.05 - np.abs(x-END)/(reach(y) + tongue[y]) + blur(-.4, .4, 14) > 0
            on &= y >= rows[0] + arch*np.clip(np.abs(x-END)/190, 0, 1)
            for run in np.split(x, np.nonzero(np.diff(on))[0] + 1):
                if len(run) < 6:
                    on[run] = np.abs(run[0]-END) < 60
            out[y, on] = (*bytes.fromhex(ink(y)), 255)
            out[y, on & (blur(0, 1, 16) > .86)] = (*bytes.fromhex(grain(y)), 255)
        return Image.fromarray(out)

    far = sheet((114, 128), lambda y: 125, lambda y: "efb477", lambda y: "e59c68")
    bank(far, 115, [(END-196,24,104,62), (END+128,29,128,78)], "ffd491 f5bd78 e59c68 d48c65 ffe1a0", False)
    bank(far, 116, [(END,64,220,120)], "ffda89 f7b660 dc874e b95c40 fff0ae", False)
    bank(far, 116, [(END-118,24,150,84), (END+92,15,96,56), (END+206,9,84,46), (END-262,9,52,40)],
         "ffcf75 f6aa50 d57539 a94d36 ffe49b", False)
    far.crop((0, 50, w, 128)).save(OUT/"dune-end-valley.png")

    road = sheet((116, 172), lambda y: 105 + (y-116)*1.6, lambda y: "ffcd76" if y < 121 else "f6b55e" if y < 138 else "ffca77",
                 lambda y: "e99b4d" if y < 138 else "f5b25d", arch=13)
    road.crop((0, 116, w, 172)).save(OUT/"dune-end-road.png")

    near = Image.new("RGBA", (w, H))
    bank(near, 190, [(END+124,22,130,84), (END-150,20,130,90), (END,41,205,132)],
         "ffbf61 eb8c3d bf592f 8d3e35 ffd47a", False)
    near.crop((0, 146, w, H)).save(OUT/"dune-end-near.png")
    print("CLEAR in ride.js:", clear_columns(np.asarray(far)[..., 3] > 0))


def clear_columns(last):
    """The columns of valley-dunes to cut at, where no crest follows the last dune's own closely for long: neither as a
    thin line over any part of it, nor as a second top."""
    im = Image.open(OUT/"valley-dunes.png").convert("RGBA")
    crest = (np.asarray(im.crop((1, 1, W+1, H+1)) if im.width > W else im)[..., 3] > 0).argmax(0)
    top = np.where(last.any(0), last.argmax(0), H)

    def longest(cut, side, rows, above):
        k = side*np.arange(190)
        over = top[END+k] - crest[(cut+k) % W]
        near = (over > 0) & (over <= rows) & (top[END+k] < above)
        return max(len(run) if near[run[0]] else 0 for run in np.split(np.arange(190), np.nonzero(np.diff(near))[0] + 1))

    clear = np.array([all(longest(c, side, 4, 100) <= 14 and longest(c, side, 16, 80) <= 14 for side in (-1, 1)) for c in range(W)])
    out = []
    for run in np.split(np.arange(W), np.nonzero(np.diff(clear))[0] + 1):
        if clear[run[0]] and len(run) >= 3:
            n = max(1, round(len(run)/24))
            out += [int(run[0] + (j+.5)*len(run)/n) for j in range(n)]
    return out


def sea():
    """The open water under a ship, in three planes like the land's."""
    rng = random.Random(641)
    c = ["#"+v for v in SEA.split()]
    for layer in ("valley", "road", "near"):
        im = Image.new("RGBA", (W, H))
        p = ImageDraw.Draw(im)

        def wave(x, y, length, colour):
            # One that runs off the right edge comes back in at the left, so the picture repeats without a join.
            for at in (x, x - W):
                p.line((at, y, at + length, y), colour)

        if layer == "valley":
            p.rectangle((0, 106, W, H), c[3])
            for _ in range(1900):
                x, y = rng.randrange(W), rng.randrange(106, 138)
                wave(x, y, rng.randrange(2, 32), rng.choice(c[2:6]))
        elif layer == "road":
            for _ in range(2500):
                x, y = rng.randrange(W), rng.randrange(130, 180)
                wave(x, y, rng.randrange(1, 12), c[rng.choice([2, 3, 4, 5, 6])])
        else:
            for _ in range(140):
                x, y = rng.randrange(W), rng.randrange(157, 181)
                wave(x, y, rng.randrange(4, 29), rng.choice(c))
        im.save(OUT / f"{layer}-sea.png")


def signals():
    """The pennant raised by a traveller who waits for your word, amber with a white mark, and by one whose work
    failed, black with a red cross. The pole stands at the right and the cloth tapers back from it, in two poses."""
    for kind, cloth, dark, edge in (("wait", "#e8a02a", "#a8651c", "#ffd88a"), ("error", "#2a2028", "#120c12", "#d8443a")):
        for pose in range(2):
            im = Image.new("RGBA", (40, 58))
            p = ImageDraw.Draw(im)
            p.line((36, 57, 37, 3), "#532e28", 2)
            p.polygon([(37, 0), (39, 4), (35, 4)], "#fbd283")
            for x in range(36):
                y = int(6 + np.sin(x*.2 + pose*1.1)*1.6 + (36 - x)*.1)
                h = int(17 - (36 - x)*.22)
                p.line((x, y, x, y + max(2, h)), cloth if x % 12 < 9 else dark)
                p.point((x, y), edge)
                p.point((x, y + max(2, h)), dark)
            mid = (22, int(6 + np.sin(22*.2 + pose*1.1)*1.6 + 12*.1) + 7)
            if kind == "wait":
                p.line((mid[0], mid[1] - 4, mid[0], mid[1] + 1), "#fff6dc", 2)
                p.rectangle((mid[0], mid[1] + 3, mid[0] + 1, mid[1] + 4), "#fff6dc")
            else:
                p.line((mid[0] - 3, mid[1] - 3, mid[0] + 3, mid[1] + 3), "#e8473c", 2)
                p.line((mid[0] - 3, mid[1] + 3, mid[0] + 3, mid[1] - 3), "#e8473c", 2)
            im.save(OUT/f"signal-{kind}-{pose}.png")


def details():
    rng = random.Random(12)
    im = Image.new("RGBA", (260, 34))
    p = ImageDraw.Draw(im)
    for y in range(34):
        x = int(130+np.sin(y*.26)*y*1.9)
        w = int(3+y*1.3)
        p.line((x-w-2,y,x+w+2,y), "#a7874d")
        p.line((x-w,y,x+w,y), "#508d9a")
        for _ in range(6):
            a = x+rng.randrange(-w,w)
            p.line((a,y,a+rng.randrange(1,8),y), rng.choice(["#326975","#e9ce8d","#75aba7"]))
    im.save(OUT/"river.png")
    for pose in range(2):
        im = Image.new("RGBA", (62, 70))
        p = ImageDraw.Draw(im)
        p.line((58,69,60,3),"#532e28",2)
        p.polygon([(60,0),(62,5),(58,5)],"#fbd283")
        for x in range(60):
            y = int(10 + np.sin(x*.15+pose*.8)*2 + (60-x)*.12)
            h = int(3+x*.23)
            p.line((x,y,x,y+h), "#ac2821" if x%21 < 13 else "#861a22")
            p.point((x,y), "#f1914b")
            p.point((x,y+h),"#601931")
        p.polygon([(46,11),(51,16),(46,21),(41,16)], "#edaf49")
        p.polygon([(46,14),(48,16),(46,18),(44,16)], "#8e211e")
        im.save(OUT/f"pennant-{pose}.png")
    # Dust kicked up behind a walker: soft puffs of one sandy colour, kept clear of the picture's edges.
    yy, xx = np.mgrid[0:16, 0:52].astype(float)
    cloud = np.zeros((16, 52))
    for _ in range(40):
        x = rng.randrange(6, 46)
        y = 3 + x*.17 + rng.randrange(-2, 3)
        r = rng.randrange(2, 4)
        cloud += np.exp(-((xx - x)**2 + (yy - y)**2) / (2*r*r)) * rng.randrange(30, 90) / 100
    edge = np.minimum.reduce([xx, 51 - xx, yy, 15 - yy])
    alpha = np.clip(cloud, 0, 1) * np.clip(edge / 3, 0, 1) * 130
    dust = np.zeros((16, 52, 4), np.uint8)
    dust[..., :3] = (255, 196, 115)
    dust[..., 3] = alpha.round()
    im = Image.fromarray(dust)
    im.save(OUT/"dust.png")
    im = Image.new("RGBA", (32, 12))
    ImageDraw.Draw(im).arc((-2,-16,33,10),0,180,"#583425",2)
    im.save(OUT/"rein.png")
    # Two-tone braided lead with a brass fitting at either end.
    im = Image.new("RGBA", (86, 34))
    p = ImageDraw.Draw(im)
    line = [(x, round(4+22*np.sin(np.pi*(x-4)/77))) for x in range(4,82)]
    p.line(line, "#391e22", 5)
    p.line([(x,y-1) for x,y in line], "#e7ac59", 2)
    for x in (4,81):
        p.ellipse((x-4,0,x+4,8), "#ffc25e", "#542820", 2)
    im.save(OUT/"horse-rope.png")


if __name__ == "__main__":
    import ride_coast
    import ride_lake
    import ride_landmarks
    import ride_scenery
    import ride_shade
    import ride_walk
    ride_landmarks.build()
    details()
    signals()
    ride_walk.build()
    dunes()
    dune_ends()
    sea()
    for name in ride_scenery.SKIES:
        ride_scenery.sky(name)
    ride_scenery.grounds()
    for style in ride_scenery.VILLAGES:
        ride_scenery.village(style)
    ride_scenery.sun()
    ride_scenery.ridges()
    ride_scenery.clean()
    ride_coast.build()
    ride_lake.build()
    ride_shade.build()
