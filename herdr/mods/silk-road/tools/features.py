"""Peaks, the names of rivers and ranges, glints on the water, and the colours of the land along each road.

Peak coordinates come from Wikipedia (which takes them from Wikidata) and are kept in geo/peaks.json."""
import json
import math

import numpy as np
from PIL import Image
from scipy import ndimage

import geo
import terrain
from gazetteer import lookup

# id, Wikipedia title, name, height in metres, rank (0 is shown from afar), range, what its card tells.
PEAKS = [
    ("everest", "Mount Everest", "Everest", 8849, 0, "Himalaya",
     "The highest mountain on Earth. Tibetans call it Chomolungma, Goddess Mother of the World. From Tingri, on the road "
     "between Lhasa and Nepal, it fills the southern sky. First climbed in 1953."),
    ("k2", "K2", "K2", 8611, 0, "Karakoram",
     "The second highest mountain on Earth, and far harder to climb than Everest. It stands deep in the Karakoram, "
     "days of glacier away from any road. First climbed in 1954."),
    ("kangchenjunga", "Kangchenjunga", "Kangchenjunga", 8586, 0, "Himalaya",
     "The third highest mountain, on the border of Nepal and Sikkim. Its name means Five Treasures of the Snow. "
     "Climbers stop just short of the top, out of respect for the people who hold it sacred."),
    ("nangaparbat", "Nanga Parbat", "Nanga Parbat", 8126, 0, "Himalaya",
     "The Naked Mountain, the western end of the Himalaya. It rises seven kilometres above the Indus gorge, where "
     "travellers from Gilgit to the plains passed below it."),
    ("kailash", "Mount Kailash", "Kailash", 6638, 0, "Gangdise",
     "The holiest mountain of Asia, sacred to Hindus, Buddhists, Jains and the Bon faith. Pilgrims walk the 52 km path "
     "around it but never climb it. The Indus, Sutlej and Yarlung Tsangpo all rise near it."),
    ("damavand", "Mount Damavand", "Damavand", 5610, 0, "Alborz",
     "The highest mountain of Iran and the highest volcano in Asia. In the Shahnameh, the hero Fereydun chains the "
     "demon king Zahhak inside it. Caravans at Rayy saw its white cone to the north-east."),
    ("ararat", "Mount Ararat", "Ararat", 5137, 0, "Armenian Highlands",
     "A great volcano with two summits. In Genesis, Noah's Ark comes to rest on the mountains of Ararat. It rises "
     "beside the road from Tabriz to Erzurum."),
    ("elbrus", "Mount Elbrus", "Elbrus", 5642, 0, "Caucasus",
     "The highest mountain of the Caucasus, a sleeping volcano with twin summits. Greek myth chained Prometheus "
     "somewhere in these mountains."),
    ("makalu", "Makalu", "Makalu", 8485, 1, "Himalaya", "The fifth highest mountain, a lone four-sided pyramid 19 km east of Everest."),
    ("choyu", "Cho Oyu", "Cho Oyu", 8188, 1, "Himalaya",
     "The sixth highest mountain. The Nangpa La, a glacier pass beside it, was a trade route for Sherpa and Tibetan "
     "yak caravans carrying salt and wool."),
    ("dhaulagiri", "Dhaulagiri", "Dhaulagiri", 8167, 1, "Himalaya",
     "The White Mountain, seventh highest. With Annapurna it walls the Kali Gandaki gorge, an old salt road from "
     "Tibet to India and one of the deepest valleys on Earth."),
    ("manaslu", "Manaslu", "Manaslu", 8163, 1, "Himalaya", "The Mountain of the Spirit, eighth highest, in central Nepal."),
    ("annapurna", "Annapurna", "Annapurna", 8091, 1, "Himalaya",
     "Named for the goddess of food and plenty. In 1950 it became the first mountain over 8,000 m to be climbed."),
    ("shishapangma", "Shishapangma", "Shishapangma", 8027, 1, "Himalaya",
     "The only 8,000 m mountain wholly in Tibet. It stands above the road from Lhasa to Kyirong and Nepal."),
    ("nandadevi", "Nanda Devi", "Nanda Devi", 7816, 1, "Himalaya",
     "The Bliss-Giving Goddess, the highest mountain wholly in India. Its snows feed the headwaters of the Ganges."),
    ("namchabarwa", "Namcha Barwa", "Namcha Barwa", 7782, 1, "Himalaya",
     "The eastern end of the Himalaya. The Yarlung Tsangpo curls round it through the deepest canyon on Earth, then "
     "turns south to become the Brahmaputra."),
    ("muztagh", "Muztagh Ata", "Muztagh Ata", 7546, 1, "Pamir",
     "The Father of Ice Mountains, a huge white dome beside the road from Kashgar to Tashkurgan. Xuanzang passed it "
     "on his way home in 644."),
    ("kongur", "Kongur Tagh", "Kongur Tagh", 7649, 1, "Kongur Shan",
     "The highest peak at the western end of the Kunlun, just north of Muztagh Ata, above the Kashgar road."),
    ("tirichmir", "Tirich Mir", "Tirich Mir", 7708, 1, "Hindu Kush", "The highest mountain of the Hindu Kush, above the valley of Chitral."),
    ("rakaposhi", "Rakaposhi", "Rakaposhi", 7788, 1, "Karakoram",
     "A wall of ice that rises six kilometres above the Hunza valley. Travellers between Gilgit and Hunza look up at "
     "it for a whole day."),
    ("gongga", "Mount Gongga", "Minya Konka", 7556, 1, "Hengduan",
     "The highest mountain of Sichuan. It towers over the Dadu river and the Luding chain bridge on the tea road to Tibet."),
    ("jengish", "Jengish Chokusu", "Victory Peak", 7439, 1, "Tian Shan", "The highest point of the Tian Shan, the Heavenly Mountains."),
    ("khantengri", "Khan Tengri", "Khan Tengri", 7010, 2, "Tian Shan",
     "The Lord of the Spirits, a marble pyramid in the central Tian Shan that glows red at sunset."),
    ("somoni", "Ismoil Somoni Peak", "Somoni Peak", 7495, 1, "Pamir",
     "The highest mountain of the Pamirs, the Roof of the World."),
    ("amnemachin", "Amne Machin", "Amne Machin", 6282, 2, "Kunlun",
     "A holy mountain of the Amdo Tibetans, circled by pilgrims. The Yellow River bends round it."),
    ("ulughmuztagh", "Ulugh Muztagh", "Ulugh Muztagh", 6973, 2, "Kunlun", "The highest peak of the Kunlun, on the bare northern edge of Tibet."),
    ("nyenchen", "Nyenchen Tanglha", "Nyenchen Tanglha", 7162, 1, "Nyenchen Tanglha",
     "A mountain god who guards the sacred lake Namtso. The road from Nagqu to Lhasa runs along its foot."),
    ("chomolhari", "Jomolhari", "Chomolhari", 7326, 2, "Himalaya",
     "A holy mountain on the border of Tibet and Bhutan, above the old trade road through the Chumbi valley."),
    ("noshaq", "Noshaq", "Noshaq", 7492, 2, "Hindu Kush", "The highest mountain of Afghanistan, at the head of the Wakhan corridor."),
    ("kazbek", "Mount Kazbek", "Kazbek", 5054, 1, "Caucasus",
     "A volcano above the Darial Gorge, the old gate through the Caucasus. In Georgian legend the hero Amirani is "
     "chained to it."),
    ("sabalan", "Mount Sabalan", "Sabalan", 4811, 2, "Armenian Highlands", "A volcano with a crater lake at its top, near Ardabil."),
    ("erciyes", "Mount Erciyes", "Erciyes", 3917, 1, "Anatolia",
     "An old volcano above Kayseri. Its ash made the soft rock of Cappadocia, carved into fairy chimneys and cave churches."),
    ("sinai", "Mount Sinai", "Mount Sinai", 2285, 1, "Sinai",
     "Where Moses received the Law, in the Bible and the Quran. Saint Catherine's Monastery has stood at its foot since the 500s."),
    ("hermon", "Mount Hermon", "Mount Hermon", 2814, 2, "Anti-Lebanon", "A snowy mountain above Damascus, seen from much of the Levant."),
    ("emei", "Mount Emei", "Mount Emei", 3099, 1, "Sichuan",
     "One of the four sacred mountains of Chinese Buddhism, near the Leshan Giant Buddha. Pilgrims climb to the Golden "
     "Summit to look over a sea of clouds."),
    ("huashan", "Mount Hua", "Huashan", 2154, 1, "Qinling",
     "The Western of China's five sacred mountains, two days east of Chang'an, known for plank paths on sheer cliffs."),
    ("wutai", "Mount Wutai", "Wutai Shan", 3061, 2, "Taihang",
     "The home of Manjushri, bodhisattva of wisdom. Pilgrims came from India, Tibet and Japan to its monasteries."),
    ("songshan", "Mount Song", "Songshan", 1512, 2, "Central China",
     "The Central sacred mountain, near Luoyang. The Shaolin Monastery stands on its slopes."),
]

# Ranges whose names follow the line of the range: the name, its size class, and points along it as (lat, lon).
RANGE_LINES = {
    "HIMALAYA": (0, [(32.4, 77.6), (30.9, 79.6), (29.6, 82.2), (28.6, 84.6), (28.0, 86.9), (27.9, 89.0), (28.1, 91.5)]),
    "KARAKORAM": (1, [(36.9, 74.0), (36.1, 75.9), (35.3, 77.7)]),
    "HINDU KUSH": (1, [(36.7, 71.6), (35.7, 69.6), (35.0, 67.9)]),
    "TIAN SHAN": (1, [(42.2, 74.0), (42.1, 77.5), (42.6, 81.0), (43.1, 84.5), (43.3, 87.5)]),
    "KUNLUN": (1, [(36.0, 80.0), (35.9, 83.5), (35.9, 87.0), (35.8, 91.0), (35.5, 95.0)]),
    "ZAGROS": (1, [(35.9, 45.6), (33.8, 47.7), (31.7, 50.2), (29.8, 52.6)]),
    "ALBORZ": (2, [(36.9, 49.6), (36.2, 51.5), (35.95, 52.9), (36.5, 54.7)]),
    "CAUCASUS": (1, [(43.4, 41.0), (42.8, 43.6), (42.1, 46.0), (41.4, 48.2)]),
    "TAURUS": (2, [(36.7, 31.0), (37.1, 33.2), (37.3, 35.2), (37.9, 37.5)]),
}
# More ranges, named at one point: the name, size class, lat, lon.
RANGE_POINTS = [
    ("ALTYN TAGH", 2, 38.3, 89.8), ("PONTIC MOUNTAINS", 2, 40.75, 38.6), ("KOPET DAG", 2, 37.7, 58.2),
    ("GANGDISE", 2, 30.7, 84.6), ("TANGGULA", 2, 32.9, 92.3), ("HENGDUAN", 2, 29.3, 99.4), ("QINLING", 2, 33.9, 107.6),
    ("SULAIMAN", 2, 30.9, 69.6), ("VINDHYA", 2, 23.6, 79.3), ("ALAI", 2, 39.75, 72.0), ("ARAVALLI", 2, 25.6, 73.8),
]

# The rivers named on the map, and the name each goes by there.
RIVER_NAMES = {
    "Ganges": "Ganges", "Yamuna": "Yamuna", "Ghaghara": "Ghaghara", "Gandaki": "Gandaki", "Son": "Son", "Chambal": "Chambal",
    "Teesta": "Teesta", "Indus": "Indus", "Sengge Zangbo": "Indus", "Sutlej": "Sutlej", "Chenab": "Chenab", "Jhelum": "Jhelum",
    "Ravi": "Ravi", "Beas": "Beas", "Kabul": "Kabul", "Amu Darya": "Amu Darya", "Panj": "Panj", "Syr Dar": "Syr Darya",
    "Zeravshan": "Zeravshan", "Murghab": "Murghab", "Hari": "Hari", "Helmand": "Helmand", "Tigris": "Tigris",
    "Euphrates": "Euphrates", "Shatt al-Arab": "Shatt al-Arab", "Nile": "Nile", "Kura": "Kura", "Aras": "Aras",
    "Kızılırmak": "Kızılırmak", "Sakarya": "Sakarya", "Tarim": "Tarim", "Yarkand": "Yarkand", "Aksu": "Aksu", "Ili": "Ili",
    "Naryn": "Naryn", "Huang": "Yellow River", "Yellow": "Yellow River", "Wei": "Wei", "Yangtze": "Yangtze",
    "Jinsha": "Jinsha", "Min": "Min", "Dadu": "Dadu", "Yalong": "Yalong", "Jialing": "Jialing", "Han": "Han",
    "Yarlung": "Yarlung Tsangpo", "Brahmaputra": "Brahmaputra", "Lhasa": "Lhasa", "Mekong": "Mekong", "Salween": "Salween",
    "Sefid Rud": "Sefid Rud", "Qezel Uzan": "Qezel Uzan", "Karkheh": "Karkheh", "Jordan": "Jordan", "Volga": "Volga",
    "Don": "Don", "Ural": "Ural", "Tongtian": "Tongtian", "Atrek": "Atrek", "Chindwin": "Chindwin", "Irtysh": "Irtysh",
}


def peaks(Es, lift):
    """Each peak at its summit as the stood-up map draws it."""
    path = geo.GEO / "peaks.json"
    found = json.loads(path.read_text()) if path.exists() else {}
    todo = [p[1] for p in PEAKS if p[1] not in found]
    for i in range(0, len(todo), 5):
        for title, (_, (lat, lon), about) in lookup(todo[i:i + 5]).items():
            found[title] = {"lat": lat, "lon": lon, "about": about}
    path.write_text(json.dumps(found, indent=1, ensure_ascii=False))
    out = []
    for pid, title, name, alt, rank, rng, text in PEAKS:
        if title not in found:
            print(f"  no coordinates for {title}")
            continue
        x, y = (float(v) for v in geo.to_map(found[title]["lon"], found[title]["lat"]))
        if not (0 <= x < geo.W and 0 <= y < geo.H):
            continue
        # The summit the map draws: the highest ground close by, raised as the land is.
        r = 4
        y0, x0 = max(0, int(y) - r), max(0, int(x) - r)
        win = Es[y0:int(y) + r + 1, x0:int(x) + r + 1]
        ky, kx = np.unravel_index(np.argmax(win), win.shape)
        sx, sy, top = x0 + kx, y0 + ky, float(win[ky, kx])
        out.append({"id": pid, "name": name, "alt": alt, "rank": rank, "range": rng, "text": text,
                    "about": found[title]["about"], "x": round(float(sx), 1), "y": round(sy - max(top, 0) / 1000 * lift, 1)})
    return out


def ranges(Es):
    """Range names along their lines, and the rest at a point, raised with the land as the map stands it up."""
    crest = ndimage.gaussian_filter(np.maximum(Es, 0), 5)
    lift = lambda x, y: float(y) - float(crest[min(crest.shape[0] - 1, max(0, int(y))), min(crest.shape[1] - 1, max(0, int(x)))]) / 1000 * terrain.LIFT
    lines = []
    for text, (size, pts) in RANGE_LINES.items():
        lat = np.array([p[0] for p in pts]); lon = np.array([p[1] for p in pts])
        x, y = geo.to_map(lon, lat)
        line = densify(np.c_[x, y], 4.0)
        lines.append([text, size, [[round(float(a), 1), round(lift(a, b), 1)] for a, b in line]])
    points = []
    for text, size, lat, lon in RANGE_POINTS:
        x, y = geo.to_map(lon, lat)
        points.append([text, round(float(x)), round(lift(x, y)), size, False])
    return lines, points


def lifted_line(xy, Es2, src):
    """Map points to where the stood-up map draws them, with whether a ridge in front hides each."""
    c = np.clip((xy[:, 0] * 2).astype(int), 0, Es2.shape[1] - 1)
    r = np.clip((xy[:, 1] * 2).astype(int), 0, Es2.shape[0] - 1)
    z = np.maximum(Es2[r, c], 0)
    ys = xy[:, 1] - z / 1000 * terrain.LIFT
    rc = np.clip((ys * 2).astype(int), 0, src.shape[0] - 1)
    hid = np.abs(src[rc, np.clip(c, 0, src.shape[1] - 1)] - xy[:, 1] * 2) > 4
    return ys, hid


def densify(xy, step):
    seg = np.hypot(*np.diff(xy, axis=0).T)
    k = np.r_[0, np.cumsum(seg)]
    if k[-1] <= 0:
        return xy
    t = np.arange(0, k[-1], step)
    return np.c_[np.interp(t, k, xy[:, 0]), np.interp(t, k, xy[:, 1])]


def chain(pieces):
    """Joins pieces of one river that meet end to end."""
    pieces = [p for p in pieces if len(p) > 1]
    near = lambda a, b: np.hypot(*(a - b)) < 1.5
    out = []
    while pieces:
        line = pieces.pop()
        grown = True
        while grown:
            grown = False
            for i, q in enumerate(pieces):
                if near(line[-1], q[0]):
                    line = np.vstack([line, q])
                elif near(line[-1], q[-1]):
                    line = np.vstack([line, q[::-1]])
                elif near(line[0], q[-1]):
                    line = np.vstack([q, line])
                elif near(line[0], q[0]):
                    line = np.vstack([q[::-1], line])
                else:
                    continue
                pieces.pop(i)
                grown = True
                break
        out.append(line)
    return out


def rivers(vec, Es2, src):
    """The named rivers as smooth lines over the stood-up map: [name, [[x, y, hidden], ...]]."""
    by = {}
    for r in vec["rivers"]:
        name = RIVER_NAMES.get(r.get("name"))
        if not name:
            continue
        p = np.array(r["pts"], float)
        x, y = geo.to_map(p[:, 0], p[:, 1])
        by.setdefault(name, []).append(np.c_[x, y])
    out = []
    for name, pieces in by.items():
        for line in chain(pieces):
            line = densify(line, 1.0)
            if len(line) < 60:
                continue
            ys, hid = lifted_line(line, Es2, src)
            pts = np.c_[line[:, 0], ys]
            pts = np.c_[ndimage.gaussian_filter1d(pts[:, 0], 3, mode="nearest"), ndimage.gaussian_filter1d(pts[:, 1], 3, mode="nearest")]
            inside = (pts[:, 0] > 2) & (pts[:, 0] < geo.W - 2) & (pts[:, 1] > 2) & (pts[:, 1] < geo.H - 2)
            keep = np.arange(0, len(pts), 3)
            run = []
            for i in keep:
                if inside[i]:
                    run.append([round(float(pts[i, 0]), 1), round(float(pts[i, 1]), 1), int(hid[i])])
                elif len(run) > 15:
                    out.append([name, run]); run = []
                else:
                    run = []
            if len(run) > 15:
                out.append([name, run])
    return out


def glints(sea1, lake1, river_lines, Es, rng):
    """Where the sun glints on the water: [x, y, star, size]. Most near coasts, some on lakes and the great rivers."""
    out = []
    coast = sea1 & ndimage.binary_dilation(~sea1, iterations=40)
    open_sea = sea1 & ~coast
    for mask, n in ((coast, 520), (open_sea, 160), (lake1, 140)):
        ys, xs = np.nonzero(mask)
        if not len(xs):
            continue
        for i in rng.choice(len(xs), min(n, len(xs)), replace=False):
            x, y = int(xs[i]), int(ys[i])
            z = max(0.0, float(Es[min(y, Es.shape[0] - 1), x]))
            out.append([x, round(y - z / 1000 * terrain.LIFT, 1)])
    for _, pts in river_lines:
        for p in pts[6::16]:
            if not p[2]:
                out.append([round(p[0], 1), round(p[1], 1)])
    return [[x, y, int(rng.random() < 0.22), round(float(0.7 + rng.random() * 0.6), 2)] for x, y in out]


def tints(art, edges):
    """The colour of the land beside each road, every 12 km, in each season: what the strip under the map shows."""
    seasons = terrain.SEASONS
    full = {}
    for s in seasons:
        img = Image.new("RGB", (geo.W * 2, geo.H * 2))
        for c in range(5):
            for r in range(2):
                img.paste(Image.open(art / f"ground-{s}-{c}{r}.png").convert("RGB"), (c * 1160, r * 1063))
        full[s] = np.asarray(img).astype(np.int16)
    ring = [(math.cos(a) * 9, math.sin(a) * 9) for a in np.linspace(0, 2 * math.pi, 12, endpoint=False)]
    for e in edges:
        pts = np.array(e["pts"], float)
        km = pts[:, 3]
        n = max(2, int(e["km"] // 12) + 1)
        out = []
        for k in np.linspace(0, e["km"], n):
            x, y = np.interp(k, km, pts[:, 0]), np.interp(k, km, pts[:, 1])
            cols = []
            for s in seasons:
                a = full[s]
                px = [a[min(a.shape[0] - 1, max(0, int(y * 2 + dy))), min(a.shape[1] - 1, max(0, int(x * 2 + dx)))] for dx, dy in ring]
                m = np.median(np.array(px), axis=0).astype(int)
                cols.append("#%02x%02x%02x" % tuple(m))
            out.append([round(float(k), 1), *cols])
        e["tint"] = out


def art_files(art):
    """The light on the water, a soft streak or a four-pointed twinkle, and the mark of a peak."""
    (art / "glint.svg").write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" width="48" height="12" viewBox="0 0 48 12"><defs>'
        '<radialGradient id="g" cx="0.5" cy="0.5" r="0.5"><stop offset="0" stop-color="#ffffff" stop-opacity="1"/>'
        '<stop offset="0.3" stop-color="#f2fbff" stop-opacity="0.75"/><stop offset="1" stop-color="#cfeefa" stop-opacity="0"/>'
        '</radialGradient></defs><ellipse cx="24" cy="6" rx="23" ry="3.2" fill="url(#g)"/>'
        '<ellipse cx="24" cy="6" rx="6" ry="1.1" fill="#ffffff"/></svg>')
    (art / "twinkle.svg").write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" width="40" height="40" viewBox="0 0 40 40"><defs>'
        '<radialGradient id="g" cx="0.5" cy="0.5" r="0.5"><stop offset="0" stop-color="#ffffff" stop-opacity="0.95"/>'
        '<stop offset="0.25" stop-color="#eaf8ff" stop-opacity="0.5"/><stop offset="1" stop-color="#cfeefa" stop-opacity="0"/>'
        '</radialGradient></defs><circle cx="20" cy="20" r="11" fill="url(#g)"/>'
        '<path d="M20 1 L21 19 L39 20 L21 21 L20 39 L19 21 L1 20 L19 19 Z" fill="#ffffff" opacity="0.95"/>'
        '<path d="M12 12 L20.5 19.5 L28 12 L20.5 20.5 L28 28 L19.5 20.5 L12 28 L19.5 19.5 Z" fill="#ffffff" opacity="0.45"/></svg>')
    (art / "peak.svg").write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" width="28" height="22" viewBox="0 0 28 22">'
        '<path d="M14 1.5 L26.5 20.5 L1.5 20.5 Z" fill="#7a6a5c" stroke="#2b1a10" stroke-width="1.6" stroke-linejoin="round"/>'
        '<path d="M14 1.5 L19.2 9.4 L16.6 8.2 L14 10.4 L11.4 8.2 L8.8 9.4 Z" fill="#ffffff"/>'
        '<path d="M14 1.5 L26.5 20.5 L17 20.5 Z" fill="#2b1a10" opacity="0.28"/></svg>')
    # Clouds as soft puffs, and their shadows on the land, in place of the old pixel clouds.
    puffs = [
        [(18, 17, 9), (30, 12, 11), (43, 15, 9), (52, 19, 6), (10, 20, 6), (32, 19, 10)],
        [(14, 18, 8), (26, 13, 9), (38, 11, 10), (50, 16, 8), (31, 20, 9)],
        [(20, 16, 10), (35, 13, 8), (46, 18, 7), (11, 19, 6), (30, 20, 8)],
    ]
    for k, ps in enumerate(puffs):
        def cloud(colour, core, edge):
            g = (f'<radialGradient id="p" cx="0.5" cy="0.5" r="0.5"><stop offset="0" stop-color="{colour}" stop-opacity="{core}"/>'
                 f'<stop offset="0.55" stop-color="{colour}" stop-opacity="{edge}"/><stop offset="1" stop-color="{colour}" stop-opacity="0"/></radialGradient>')
            body = "".join(f'<ellipse cx="{x}" cy="{y}" rx="{r * 1.35:.1f}" ry="{r * 0.8:.1f}" fill="url(#p)"/>' for x, y, r in ps)
            return f'<svg xmlns="http://www.w3.org/2000/svg" width="64" height="28" viewBox="0 0 64 28"><defs>{g}</defs>{body}</svg>'
        (art / f"cloud-{k}.svg").write_text(cloud("#ffffff", 0.62, 0.34))
        (art / f"cloud-shadow-{k}.svg").write_text(cloud("#1a1420", 0.2, 0.1))
    # Falling snow: two sheets of round flakes that tile.
    rng = np.random.default_rng(5)
    for k in range(2):
        flakes = "".join(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.2f}" fill="#ffffff" opacity="{o:.2f}"/>'
                         for x, y, r, o in zip(rng.uniform(0, 96, 70), rng.uniform(0, 96, 70), rng.uniform(0.45, 1.0, 70), rng.uniform(0.55, 0.95, 70)))
        (art / f"snow-{k}.svg").write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="384" height="384" viewBox="0 0 96 96">{flakes}</svg>')


# Lakes named on the map: Natural Earth's name, and the name shown.
LAKE_NAMES = {
    "Issyk-Kul": "Issyk-Kul", "Qinghai": "Qinghai Lake", "Namtso": "Namtso", "Van": "Lake Van", "Urmia": "Lake Urmia",
    "Manasarovar": "Manasarovar", "Balkhash": "Balkhash", "Sevan": "Lake Sevan", "Bosten": "Bosten Lake",
    "Aral Sea": "Aral Sea", "Dead Sea": "Dead Sea", "Sea of Galilee": "Sea of Galilee", "Tuz": "Lake Tuz",
    "Lop Nur": "Lop Nur", "Pangong Tso": "Pangong Tso", "Yamdrok": "Yamdrok Tso", "Siling": "Siling Co",
    "Hammar": "Hammar", "Alakol": "Alakol", "Ngoring": "Ngoring", "Gyaring": "Gyaring",
}

# Lands of old, named faintly: name, lat, lon, what its card says.
KINGDOMS = [
    ("SOGDIANA", 40.45, 65.4, "Sogdiana", "The land of the Sogdian merchants of Samarkand and Bukhara, who ran much of the Silk Road's trade from the 300s to the 700s. Their language was the road's common tongue."),
    ("BACTRIA", 37.55, 68.7, "Bactria", "A Greek kingdom after Alexander, then the heart of the Kushan empire, whose kings spread Buddhism north. Balkh, its capital, was called the Mother of Cities."),
    ("GANDHARA", 34.95, 72.25, "Gandhara", "Where Greek and Indian art met: the first Buddhas carved in human form came from here, from about 100 BCE to 500 CE. Taxila and Peshawar were its cities."),
    ("PARTHIA", 36.35, 56.4, "Parthia", "The Parthian kings held the road between Rome and China from 247 BCE to 224 CE, and grew rich on the silk that crossed their land."),
    ("SASANIAN PERSIA", 32.4, 53.6, "Sasanian Persia", "Persia's last great empire before Islam, from 224 to 651, ruled from Ctesiphon. Its silver, glass and textiles travelled as far as Japan."),
    ("BYZANTIUM", 40.6, 30.3, "Byzantium", "The eastern Roman empire, ruled from Constantinople from 330 until 1453. In the 550s monks smuggled silkworm eggs to it from the east, ending China's monopoly on silk."),
    ("MAGADHA", 24.6, 86.1, "Magadha", "The kingdom of Pataliputra. The Maurya and Gupta emperors ruled most of India from here, and the Buddha taught in its towns."),
    ("TANG CHINA", 36.0, 104.6, "Tang China", "The Tang dynasty, 618 to 907, when Chang'an was the largest city on Earth and the Silk Road at its busiest."),
    ("TIBETAN EMPIRE", 30.1, 95.0, "The Tibetan empire", "Founded by Songtsen Gampo in the 600s. At its height, in the 700s and 800s, it held Dunhuang and much of the Tarim basin."),
    ("KHOTAN", 36.55, 79.7, "Khotan", "A Buddhist kingdom on the southern road, famous for its jade. Its people learned to raise silkworms early, through a Chinese princess, the story says."),
    ("XIONGNU", 44.6, 103.0, "The Xiongnu", "A nomad empire of the Mongolian steppe, rivals of Han China from about 200 BCE. The Great Wall in the Hexi corridor was built against them."),
    ("KHWAREZM", 42.2, 60.0, "Khwarezm", "An oasis kingdom on the lower Oxus, beside the Aral Sea. Its scholars included al-Khwarizmi, whose name gave us the word algorithm."),
]

# What a river's card says: about how long it is (km), where it rises, where it ends, and a line about it.
RIVER_NOTES = {
    "Ganges": (2525, "the Gangotri glacier, Himalaya", "the Bay of Bengal", "India's holiest river. Pilgrims bathe in it at Varanasi and at Prayag, where the Yamuna joins it."),
    "Yamuna": (1376, "the Yamunotri glacier, Himalaya", "the Ganges at Prayag", "It flows past Delhi and Mathura, the town of Krishna."),
    "Indus": (3180, "the Tibetan plateau near Mount Kailash", "the Arabian Sea", "India takes its name from it. The cities of the Indus valley grew on its banks some 4,500 years ago."),
    "Sutlej": (1450, "Lake Rakshastal, Tibet", "the Chenab, and so the Indus", "The easternmost of the five rivers that give the Punjab its name."),
    "Chenab": (970, "the Himalaya of Himachal", "the Indus", "One of the five rivers of the Punjab."),
    "Jhelum": (725, "the Vale of Kashmir", "the Chenab", "The Hydaspes of the Greeks. Alexander fought King Porus on its bank in 326 BCE."),
    "Ravi": (720, "the Himalaya of Himachal", "the Chenab", "Lahore stands on its bank."),
    "Beas": (470, "the Rohtang Pass, Himachal", "the Sutlej", "The Hyphasis of the Greeks, where Alexander's army refused to go any further east."),
    "Kabul": (700, "the Hindu Kush west of Kabul", "the Indus near Attock", "Its valley, through the Khyber Pass, was the road from Central Asia down to India."),
    "Amu Darya": (2400, "the Pamirs", "the Aral Sea", "The Oxus of the Greeks. Persian legend made it the border between Iran and Turan, between the farmers and the steppe."),
    "Panj": (920, "the Pamirs", "the Amu Darya", "The upper Oxus, along the Wakhan corridor."),
    "Syr Darya": (2210, "the Tian Shan", "the Aral Sea", "The Jaxartes of the Greeks. Alexander founded Alexandria the Furthest on it, at today's Khujand."),
    "Zeravshan": (880, "the Zeravshan glacier", "the desert beyond Bukhara", "Its name means scatterer of gold. It waters Samarkand and Bukhara, and dies in the sand."),
    "Murghab": (850, "the mountains of western Afghanistan", "the Karakum desert", "Its oasis fed Merv, one of the great cities of the road."),
    "Hari": (1100, "the mountains of central Afghanistan", "the Karakum desert", "It waters Herat."),
    "Helmand": (1150, "the Hindu Kush", "the Hamun lakes of Sistan", "The longest river of Afghanistan, ending in a basin with no way to the sea."),
    "Tigris": (1850, "the Taurus mountains", "the Shatt al-Arab", "Ctesiphon and then Baghdad stood on its banks."),
    "Euphrates": (2800, "the Armenian highlands", "the Shatt al-Arab", "Babylon and Dura-Europos stood on it. With the Tigris it made Mesopotamia, the land between the rivers."),
    "Shatt al-Arab": (200, "the meeting of the Tigris and Euphrates", "the Persian Gulf", "Basra's ships sailed down it to India and China."),
    "Nile": (6650, "the lakes of East Africa", "the Mediterranean", "The longest river on Earth. Its delta fed Egypt, and Alexandria grew rich at its mouth."),
    "Yellow River": (5460, "the Bayan Har mountains, Qinghai", "the Bohai Sea", "The cradle of Chinese civilisation. At Lanzhou great waterwheels lifted its water onto the fields."),
    "Wei": (820, "the hills of Gansu", "the Yellow River", "Chang'an, the eastern end of the road, stood in its valley."),
    "Yangtze": (6300, "the Tanggula mountains, Tibet", "the East China Sea", "The longest river of Asia."),
    "Jinsha": (2300, "the Tibetan plateau", "the Yangtze at Yibin", "The upper Yangtze. Its name means river of golden sand."),
    "Min": (735, "the Min mountains", "the Yangtze at Yibin", "At Dujiangyan, works built in 256 BCE still split it to water the Chengdu plain."),
    "Dadu": (1060, "the Qinghai highlands", "the Min at Leshan", "The Luding chain bridge crosses it, and the Leshan Buddha watches where it meets the Min."),
    "Yalong": (1570, "the Bayan Har mountains", "the Jinsha", "It cuts deep gorges through the Hengduan mountains."),
    "Jialing": (1120, "the Qinling mountains", "the Yangtze at Chongqing", "Its gorges carried the old road from Chang'an down to Sichuan."),
    "Han": (1530, "the Qinling mountains", "the Yangtze at Wuhan", "Hanzhong stands on it, and the Han dynasty took its name from it."),
    "Yarlung Tsangpo": (2060, "the Angsi glacier near Kailash", "the plains of Assam, as the Brahmaputra", "The highest great river on Earth. Shigatse and the Lhasa valley lie beside it."),
    "Brahmaputra": (2900, "the Angsi glacier, Tibet", "the Bay of Bengal", "The Yarlung Tsangpo of Tibet, renamed when it breaks through the Himalaya into India."),
    "Lhasa": (450, "the Nyenchen Tanglha", "the Yarlung Tsangpo", "Lhasa and the Potala stand in its valley."),
    "Tarim": (2030, "the meeting of the Yarkand and Khotan rivers", "the sands near Lop Nur", "Its water once reached Lop Nur, where Loulan stood. When the river moved, the town died."),
    "Yarkand": (1100, "the Karakoram", "the Tarim", "It waters the oasis of Yarkand."),
    "Aksu": (280, "the Tian Shan", "the Tarim", "The most plentiful source of the Tarim's water."),
    "Ili": (1440, "the Tian Shan", "Lake Balkhash", "Its valley was the way from the Tarim into the steppe."),
    "Naryn": (807, "the Tian Shan", "the Syr Darya", "The upper Syr Darya, through the high valleys of Kyrgyzstan."),
    "Kura": (1360, "the highlands of eastern Turkey", "the Caspian Sea", "The main river of the Caucasus."),
    "Aras": (1070, "the highlands of eastern Turkey", "the Kura", "The Araxes of the ancients, long a border of Persia."),
    "Kızılırmak": (1350, "central Anatolia", "the Black Sea", "The Halys of the Greeks. Croesus was told that if he crossed it he would destroy a great empire: it was his own."),
    "Sakarya": (720, "central Anatolia", "the Black Sea", "It flows past Gordion, where Alexander cut the knot."),
    "Jordan": (250, "Mount Hermon", "the Dead Sea", "The river of the Bible, flowing from the Sea of Galilee into the Dead Sea."),
    "Sefid Rud": (670, "the Zagros and Alborz", "the Caspian Sea", "The only river to break through the Alborz to the Caspian."),
    "Son": (780, "central India", "the Ganges", "Pataliputra stood where the Son met the Ganges."),
    "Ghaghara": (1080, "the Himalaya near Manasarovar", "the Ganges", "A great river of the plain, joining the Ganges above Pataliputra."),
    "Gandaki": (630, "the Tibetan border of Nepal", "the Ganges at Patna", "Its upper course, the Kali Gandaki, cuts one of the deepest gorges on Earth."),
    "Mekong": (4900, "the Tibetan plateau", "the South China Sea", "Its upper course runs beside the Yangtze and the Salween through the Hengduan mountains."),
    "Salween": (2800, "the Tibetan plateau", "the Andaman Sea", "It runs beside the Mekong and the Yangtze in the Three Parallel Rivers gorges."),
    "Volga": (3530, "the Valdai hills", "the Caspian Sea", "The longest river of Europe."),
    "Ural": (2430, "the Ural mountains", "the Caspian Sea", "The old line between Europe and Asia."),
}

# What a range's card says: its highest peak, and a line about it.
RANGE_NOTES = {
    "HIMALAYA": ("Everest, 8,849 m", "The highest range on Earth, 2,400 km long. The road from Lhasa to Nepal crosses it at Kyirong, under Shishapangma."),
    "KARAKORAM": ("K2, 8,611 m", "The most glaciated range outside the poles. The Khunjerab and Karakoram passes lead over it between the Tarim and Kashmir."),
    "HINDU KUSH": ("Tirich Mir, 7,708 m", "Alexander crossed it in 329 BCE. The road from Bactria to India climbs over it to Bamiyan and Kabul."),
    "TIAN SHAN": ("Victory Peak, 7,439 m", "The Heavenly Mountains. Their snows water the oases of the northern road, from Hami to Kashgar."),
    "KUNLUN": ("Liushi Shan, 7,167 m", "The northern wall of Tibet. Khotan's famous jade was washed down from it by the rivers."),
    "ZAGROS": ("Zard-Kuh, about 4,500 m", "The wall between Mesopotamia and the Iranian plateau. The Khorasan road climbs it past Behistun."),
    "ALBORZ": ("Damavand, 5,610 m", "It walls the Caspian off from the plateau. The road east from Rayy runs along its southern foot."),
    "CAUCASUS": ("Elbrus, 5,642 m", "Between the Black Sea and the Caspian. The Darial Gorge was the one road through it."),
    "TAURUS": ("Demirkazık, 3,756 m", "Along the south of Anatolia. The Cilician Gates were the pass from the plateau down to Tarsus and Syria."),
    "PAMIR": ("Somoni Peak, 7,495 m", "The Roof of the World, where the Hindu Kush, Karakoram, Kunlun and Tian Shan meet."),
    "QILIAN SHAN": ("about 5,800 m", "Its snows feed the rivers of the Hexi Corridor, the narrow way from China to the west."),
    "ALTYN TAGH": ("about 6,100 m", "It walls the Tarim basin off from Tibet, south of Lop Nur."),
    "PONTIC MOUNTAINS": ("Kaçkar, 3,937 m", "Behind Trebizond. The Zigana Pass carried the road up from the Black Sea to Erzurum."),
    "KOPET DAG": ("about 3,200 m", "The border range between Persia and the Karakum. Nishapur and Tus lie behind it."),
    "GANGDISE": ("Kailash, 6,638 m", "The Transhimalaya, north of the Himalaya, holding the holy mountain Kailash."),
    "TANGGULA": ("Geladaindong, 6,621 m", "The Yangtze rises here. The road from Qinghai to Lhasa crosses it at over 5,000 m."),
    "HENGDUAN": ("Minya Konka, 7,556 m", "Ranges running north to south between deep gorges: the tea road to Tibet crossed them one by one."),
    "QINLING": ("Taibai Shan, 3,767 m", "The line between north and south China. Plank roads on its cliffs carried the road from Chang'an to Sichuan."),
    "SULAIMAN": ("Takht-e-Sulaiman, 3,487 m", "Between Afghanistan and the Indus plain, crossed by the Gomal and Bolan passes."),
    "VINDHYA": ("about 750 m", "Low hills that mark the southern edge of the Ganges plain."),
    "ALAI": ("about 5,900 m", "North of the Pamirs. The road from Kashgar to the Ferghana valley crosses it at Irkeshtam."),
    "ARAVALLI": ("Guru Shikhar, 1,722 m", "One of the oldest ranges on Earth, worn low over a billion years, west of Delhi."),
}


def lakes(vec, Es):
    """Lake names at the deepest point inside each lake, raised with its water."""
    import preview
    out = []
    for name, shown in LAKE_NAMES.items():
        rings = [r for p in vec["lakes"] if p.get("name") == name for r in p["rings"]]
        pt = rings and preview.label_point(rings)
        if not pt:
            continue
        x, y = pt
        z = float(Es[min(Es.shape[0] - 1, int(y)), min(Es.shape[1] - 1, int(x))])
        out.append([shown, round(float(x), 1), round(float(y) - max(z, 0) / 1000 * terrain.LIFT, 1)])
    return out


def kingdoms(Es):
    """The lands of old, each at its point raised with the land."""
    out = []
    for text, lat, lon, title, story in KINGDOMS:
        x, y = (float(v) for v in geo.to_map(lon, lat))
        z = float(Es[int(y), int(x)])
        out.append([text, round(x), round(y - max(z, 0) / 1000 * terrain.LIFT), title, story])
    return out
