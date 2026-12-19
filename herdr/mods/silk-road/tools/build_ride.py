"""Generate Ride Along's pixel-art planes from the same road network and ETOPO1 grid as the atlas.

Run from the mod directory with python3 tools/build_ride.py. The ridge is a stylized oblique
projection of the terrain beside each road. The nearer repeating planes are illustrative.
"""
import json
import random
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import map_coordinates, gaussian_filter1d

import geo

OUT = Path(__file__).resolve().parents[1] / "art" / "ride"
OUT.mkdir(exist_ok=True)
W, H = 768, 180


def color(hexcode):
    return np.array(list(bytes.fromhex(hexcode)), dtype=float)


def mix(a, b, t):
    return tuple(np.clip(a + (b - a) * t, 0, 255).astype(int))


def skylight(name, top, mid, bottom, shade, rim):
    rng = random.Random(79)
    im = Image.new("RGB", (W, H))
    pen = ImageDraw.Draw(im)
    for y in range(H):
        f = min(y / 96, 1)
        a, b = (top, mid) if f < .55 else (mid, bottom)
        t = f / .55 if f < .55 else (f - .55) / .45
        pen.line((0, y, W, y), mix(color(a), color(b), t))
    if name == "night":
        for _ in range(400):
            x, y = rng.randrange(W), rng.randrange(96)
            pen.point((x, y), rng.choice(["#49578a", "#7488bb", "#ffe4ae"]))
            if rng.random() < .023:
                pen.line((x-1, y, x+1, y), "#c9dbef")
                pen.line((x, y-1, x, y+1), "#c9dbef")
    for _ in range(26):
        x, y = rng.randrange(W), rng.randrange(6, 94)
        for _ in range(20):
            xx = x + rng.randrange(-51, 52)
            yy = y + int((xx-x)*.075) + rng.randrange(-2, 3)
            pen.line((xx, yy+1, xx+rng.randrange(3, 25), yy+1), "#"+rim)
            pen.line((xx, yy, xx+rng.randrange(4, 22), yy), "#"+shade)
    for _ in range(16):
        x, y = rng.randrange(W), rng.randrange(20, 84)
        for _ in range(13):
            xx = x+rng.randrange(-36, 36)
            yy = y+(xx-x)//9+rng.randrange(-2, 3)
            r = rng.randrange(3, 12)
            pen.ellipse((xx-r, yy-r//2, xx+r, yy+r//2+1), "#"+rim)
            pen.ellipse((xx-r, yy-r//2, xx+r, yy+r//2), "#"+shade)
    if name != "night":
        for x, y in [(365, 31), (373, 27), (361, 25), (389, 30), (382, 34)]:
            pen.line((x-3, y-1, x, y+1, x+3, y-1), "#4b4055")
    im.save(OUT / f"sky-{name}.png")


def ridges():
    terrain, (west, east, north, south) = geo.elevation()
    net = json.loads((geo.GEO / "network.json").read_text())
    for edge in net["edges"]:
        if edge["sea"]:
            continue
        # Unroll the road through the centre of a scrolling strip. Smooth bends before
        # sampling across the route so a hairpin cannot fold the whole horizon back.
        pts = np.array(edge["pts"])[:, :2]
        dist = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
        width = 768 + min(1500, max(120, round(edge["km"])))
        u = np.linspace(0, dist[-1], width-768)
        centre = np.stack([np.interp(u, dist, a) for a in pts.T])
        centre = gaussian_filter1d(centre, 40, axis=1)
        x, y = np.pad(centre, ((0, 0), (384, 384)), mode="edge")
        axis = pts[-1] - pts[0]
        dx, dy = axis / max(1, np.linalg.norm(axis))
        extension = (np.arange(width) - np.clip(np.arange(width), 384, width-385)) / 3
        depth = np.linspace(55, 0, 210)[:, None]
        lon, lat = geo.to_geo(x + dx*extension + dy*depth, y + dy*extension - dx*depth)
        z = map_coordinates(terrain, [(lat-north)/(south-north)*(terrain.shape[0]-1),
                                      (lon-west)/(east-west)*(terrain.shape[1]-1)],
                            order=1, mode="nearest", output=float).clip(min=0)
        # Exaggerate low relief, keeping broad floodplains low. Shade the slopes
        # with raking light and mix distant peaks into the warm horizon.
        base = gaussian_filter1d(z[-1], 48)
        height = np.maximum(0, z - base*.86) * np.minimum(1, depth/13)
        profile = (89 + (55-depth)*.41 - 67*np.tanh(height/3450)).astype(int).clip(0, 111)
        slope = np.gradient(z, axis=1) - .45*np.gradient(z, axis=0)
        light = np.round(np.clip(.4 + slope / (130 + height*.09), 0, 1)*5)/5
        snow = z > 4030 + 300*light
        pixels = np.zeros((112, width, 4), dtype=np.uint8)
        col = np.arange(width)
        dark, sun, haze = map(color, ["363050", "d78659", "c6a9ad"])
        for j in range(len(depth)):
            t = light[j, :, None]
            rgb = dark + t*(sun-dark)
            rgb[snow[j]] = color("787898") + t[snow[j]]*color("867967")
            rgb += (haze-rgb)*(.73*(1-j/210)**1.25)
            # Fill the visible slope down to the next projected sample.
            row = profile[j]
            span = np.maximum(1, (profile[j+1] if j+1 < len(depth) else 112) - row)
            indices = np.repeat(col, span)
            ys = (row - np.cumsum(span) + span)[indices] + np.arange(len(indices))
            pixels[ys, indices, :3] = rgb[indices]
            pixels[ys, indices, 3] = 255
        Image.fromarray(pixels).save(OUT / f"ridge-{edge['a']}-{edge['b']}.png")


# Colors run from foreground shadow to highlights on grass, stone and road.
PALETTES = {
    "steppe": "292337 524046 855335 a77639 ca9949 ecc36a f9dc93",
    "fields": "172936 20433a 456537 82953e aba84a dbb05b fbe192",
    "snow": "17243b 33405c 506282 8590a9 b4bcd2 d6dbe2 fff5e3",
    "alpine": "1a2131 343147 554559 795e54 a88060 c4a486 e5cb9a",
    "sea": "14233e 153955 1d556d 2b7484 58999c 87bbb6 f1deaa",
}


def dunes():
    """Wind-shaped crests, shaded slip faces and ripples. Wrap each plane at W."""
    rng = random.Random(147)
    x = np.arange(W)
    angle = x * (2*np.pi / W)

    def bank(im, floor, crests, colors):
        # A long shallow windward slope and a steep lee side. The dividing
        # ridge curves down towards the viewer as the sand spills forward.
        p = ImageDraw.Draw(im)
        lit, gold, ochre, rust, edge = ["#"+v for v in colors.split()]
        for peak, rise, left, right in crests:
            for origin in (peak-W, peak, peak+W):
                for i in range(max(0, origin-left), min(W, origin+right)):
                    dx = i-origin
                    u = abs(dx)/(left if dx < 0 else right)
                    y = floor - round(rise*(1-u)**1.55)
                    if y >= floor:
                        continue
                    p.line((i,y,i,floor), gold)
                    # In cross section the shadow narrows to a sharp horn.
                    for j in range(y, floor+1):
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


def persian_steppe():
    """Tileable plains and wooded foothills. The atlas supplies the distant skyline."""
    for season, colors in {
        "spring": "182f34 254538 416044 648044 94a849 b6c864 e1d77d",
        "summer": "342c35 504238 776036 a7833e c6a64f e4be6a f9da92",
        "autumn": "352933 514134 785738 996d36 bc9041 d6a754 ebca86",
        "winter": "1e2b37 354339 506043 717c49 939952 b6b768 d7c582",
    }.items():
        c = ["#"+v for v in colors.split()]
        # A low, sinuous path with two worn tracks through the grass.
        rng = random.Random(528)
        road = Image.new("RGBA", (W, H))
        p = ImageDraw.Draw(road)
        for x in range(W):
            a = x * 2*np.pi / W
            y = int(138+1.6*np.sin(3*a)+1.2*np.sin(8*a)+rng.random()*2)
            p.line((x,y,x,179), "#c69b66")
            p.line((x,y+1,x,154), "#dfb77a")
            p.line((x,y+3,x,y+5), "#f2cd91")
            p.line((x,y+9,x,y+11), "#ecc389")
            p.line((x,155+rng.randrange(3),x,179),c[3])
        for _ in range(600):
            x, y = rng.randrange(W), rng.randrange(140,155)
            p.line((x,y,x+rng.randrange(1,5),y),rng.choice(["#cc9f63","#eac489","#f6d79e"]))
        road.save(OUT/f"road-persia-{season}.png")

        near = Image.new("RGBA", (W,H))
        p = ImageDraw.Draw(near)
        for x in range(W):
            a = x*2*np.pi/W
            top = int(159+2*np.sin(7*a)+1.6*np.cos(11*a))
            p.line((x,top,x,179),c[2])
            p.line((x,top+5,x,179),c[1])
            p.line((x,top+12,x,179),c[0])
        for _ in range(670):
            x,y = rng.randrange(W),rng.randrange(158,183)
            h = rng.randrange(3,10) + int(2*np.cos(x*.06))
            for _ in range(7):
                tip = x+rng.randrange(-3,6)
                top = y-rng.randrange(2,max(3,h))
                ink = rng.randrange(1,5) if y < 169 else rng.randrange(3)
                for dx in (-W,0,W):
                    p.line((x+dx,y,tip+dx,top),c[ink])
                    if ink >= 3:
                        p.point((tip+dx,top),c[6])
        if season == "spring":
            for _ in range(54):
                x,y = rng.randrange(W), rng.randrange(153,170)
                p.line((x,y,x+1,y),rng.choice(["#ef5141","#ff9472","#ffe9be"]))
        near.save(OUT/f"near-persia-{season}.png")

        for wooded in (False, True):
            rng = random.Random(45)
            im = Image.new("RGBA", (W,H))
            p = ImageDraw.Draw(im)
            # Round overlapping folds, lit from one side. Keep the horizon low
            # enough to see the true relief behind it, including on the plain.
            for j, (base, freq, amp) in enumerate([(94,3,7),(103,2,9),(116,3,8),(128,4,5)]):
                for x in range(W):
                    a = x*2*np.pi/W
                    t = freq*a + j*2
                    wave = np.sin(t) + .43*np.sin(2*t+1) + .31*np.sin(7*a+j)
                    y = round(base+amp*wave*(1 if wooded else .56))
                    shade = np.cos(t)+.55*np.cos(2*t+1)
                    dark, light = ("817c79", "c4b391") if j == 0 else (c[3][1:], c[5][1:])
                    tone = min(1, max(0, .48 + shade*.32))
                    ink = mix(color(dark), color(light), round(16*tone)/16)
                    p.line((x,y,x,179),ink)
                    if shade > 0:
                        p.point((x,y),c[6])
                    for _ in range(3):
                        p.point((x,y+rng.randrange(2,15)),rng.choice([ink,ink,c[4]]))

            def tree(x, y, h, slender=False):
                # Forking trunks and individual sunlit crowns.
                p.line((x-h,y,x+2,y),c[2])
                p.line((x,y,x,y-h+2),c[0])
                for side in (-1,0,1):
                    reach = 1 if slender else int(h*.35)
                    xx = x+side*reach
                    yy = y-int(h*(.8 if not side else .63))
                    p.line((x,y-h//4,xx,yy),c[0])
                    rx = 1 if slender else max(2,round(h*.3))
                    ry = round(h*.28)
                    p.ellipse((xx-rx,yy-ry,xx+rx,yy+ry), c[1])
                    for _ in range(2*h):
                        u,v = rng.uniform(-1,1),rng.uniform(-1,1)
                        if u*u+v*v < 1:
                            p.point((xx+round(rx*u),yy+round(ry*v)),c[2+int(u>v)+int(u-v>1)])

            for x in [46,54,76,108,563,572,582,635,658,665]:
                tree(x,113, rng.randrange(13,25), True)
            # A small cluster of sun-dried brick houses beside the grove.
            for _ in range(14):
                x = rng.randrange(578,635)
                y = 110 - int((1-abs(x-606)/32)*rng.randrange(3,15))
                w = rng.randrange(5,13)
                p.rectangle((x,y,x+w,114),"#c99c68")
                p.rectangle((x,y,x+3,114),"#846050")
                p.line((x,y,x+w,y),"#f6d798")
                p.line((x+w-2,y+2,x+w-2,y+4),"#5c453b")
            if wooded:
                for _ in range(54):
                    tree(rng.randrange(14,W-14),rng.randrange(103,120),rng.randrange(5,12))
            for x in ([24,138,169,438,542,690,722] if wooded else [119,659]):
                tree(x,124,rng.randrange(15,24))
            for _ in range(1100):
                x,y = rng.randrange(W),rng.randrange(117,141)
                p.line((x,y,x+rng.randrange(1,6),y),rng.choice(c[3:]))
            for _ in range(14):
                x,y = rng.randrange(480,535),rng.randrange(117,128)
                p.line((x,y,x+3,y),c[1])
                p.rectangle((x,y-2,x+3,y-1),"#fff0c1")
                p.point((x+4,y-2),c[0])
            region = "zagros" if wooded else "plain"
            im.save(OUT/f"valley-persia-{season}-{region}.png")


def roadside(name, palette):
    rng = random.Random(641)
    c = ["#"+v for v in palette.split()]
    sea = name == "sea"
    for layer in ("valley", "road", "near"):
        im = Image.new("RGBA", (W, H))
        p = ImageDraw.Draw(im)
        if layer == "valley":
            p.rectangle((0, 106, W, H), c[3])
            for _ in range(1900):
                x, y = rng.randrange(W), rng.randrange(106, 138)
                p.line((x, y, x+rng.randrange(2, 32), y), rng.choice(c[2:6]))
            if not sea:
                # Small groves, with long sidelit edges.
                if name in ("fields", "steppe"):
                    for group in range(6):
                        start = rng.randrange(W)
                        for _ in range(7):
                            x = start + rng.randrange(-18, 19)
                            y, h = rng.randrange(111, 124), rng.randrange(12, 31)
                            p.line((x,y,x,h//5+y-h),c[0])
                            for j in range(4,h):
                                w = int(3*np.sin(np.pi*(j-4)/(h-4)))
                                p.line((x-w,y-j,x+w,y-j),c[1])
                                p.line((x,y-j,x+w,y-j),rng.choice([c[2], c[3]]))
                                p.point((x+w,y-j),c[4])
                for _ in range(38):
                    x = rng.randrange(W)
                    for _ in range(rng.randrange(2, 9)):
                        xx, y = x+rng.randrange(-16, 16), rng.randrange(106, 124)
                        h = rng.randrange(3, 13) if name != "fields" else rng.randrange(6, 23)
                        if name in ("alpine", "snow"):
                            h //= 3
                        p.line((xx, y-h, xx, y), c[1])
                        for k in range(h*4):
                            a = rng.randrange(max(1, h-1))
                            b = rng.randrange(-2, 3) if a > 2 else 0
                            p.point((xx+b, y-h+a), c[1 + (b > 0) + rng.randrange(2)])
        elif layer == "road":
            if not sea:
                p.rectangle((0, 129, W, 179), c[3])
                p.polygon([(0, 137), (W, 135), (W, 155), (0, 155)], c[5])
            for _ in range(2500):
                x, y = rng.randrange(W), rng.randrange(130 if sea else 127, 180)
                i = rng.choice([2, 3, 4, 5, 6]) if sea else rng.randrange(4, 7) if 137 < y < 154 else rng.randrange(2, 5)
                p.line((x, y, x+rng.randrange(1, 12 if sea else 7), y), c[i])
        else:
            if not sea:
                p.rectangle((0, 168, W, 180), c[0])
            for _ in range(260 if not sea else 140):
                x, y = rng.randrange(W), rng.randrange(157, 181)
                if sea:
                    p.line((x, y, x+rng.randrange(4, 29), y), rng.choice(c))
                    continue
                h = rng.randrange(2, 14)
                p.ellipse((x-h, y-h//2, x+h, y+h), c[0])
                for _ in range(h*2):
                    a, b = x+rng.randrange(-h, h+1), y-rng.randrange(h)
                    p.line((x, y, a, b), rng.choice(c[:3]))
                    if a > x and rng.random() < .5:
                        p.point((a, b), c[5])
                if rng.random() < .23:
                    p.polygon([(x-h,y),(x-h//2,y-h),(x+h//2,y-h+2),(x+h,y),(x,y+3)], c[1])
                    p.polygon([(x-h//2,y-h),(x+h//2,y-h+2),(x+h,y),(x+2,y-3)], c[2])
                    p.line((x-h//2,y-h,x+h//2,y-h+2),c[4])
        im.save(OUT / f"{layer}-{name}.png")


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
    # A distant settlement silhouette where the atlas has no specific monument.
    for style in ("adobe", "tile"):
        im = Image.new("RGBA", (180, 60))
        p = ImageDraw.Draw(im)
        for y in [40, 49, 58]:
            for _ in range(23):
                x = rng.randrange(10,165)
                h = int((1-abs(x-90)/100)*rng.randrange(10,34))
                w = rng.randrange(6,15)
                top = y-h
                p.rectangle((x,top,x+w,y), "#c57a4d")
                p.rectangle((x,top,x+w//3,y), "#814749")
                p.line((x,top,x+w,top), "#ffcd76")
                for a in range(x+w//2,x+w,4):
                    p.line((a,top+3,a,top+5),"#542f36")
                if style == "tile":
                    p.polygon([(x-3,top),(x+w//2,top-5),(x+w+3,top),(x+w,top+1),(x,top+1)],"#394052")
                elif rng.random() < .18:
                    p.pieslice((x,top-w//2,x+w,top+w//2),180,360,"#508482")
        im.save(OUT/f"village-{style}.png")
    im = Image.new("RGBA", (96,96))
    p = ImageDraw.Draw(im)
    for r in range(47, 0, -1):
        p.ellipse((48-r,48-r,48+r,48+r), (255,183,76,int(120*(1-r/48)**2)))
    p.ellipse((38,38,58,58),"#fff5b5")
    im.save(OUT/"sun.png")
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
    im = Image.new("RGBA", (52, 16))
    p = ImageDraw.Draw(im)
    for _ in range(65):
        x = rng.randrange(0,49)
        y = int(3+x*.23)+rng.randrange(-3,4)
        r = rng.randrange(1,4)
        p.ellipse((x-r,y-r,x+r,y+r),(255,196,115,rng.randrange(30,130)))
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
    import ride_landmarks
    ride_landmarks.build()
    details()
    dunes()
    persian_steppe()
    skylight("day", "245183", "79bacb", "ffe3ae", "bccfd0", "fff0cf")
    skylight("dusk", "243260", "de6963", "ffdb86", "a0556a", "ffa66a")
    skylight("night", "080e26", "202958", "775781", "31365f", "554971")
    for key, colors in PALETTES.items():
        roadside(key, colors)
    ridges()
