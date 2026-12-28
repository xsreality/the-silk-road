"""The mountains beside each road of Ride Along: real heights from the ETOPO1 grid, carved by running water, rendered in
Blender (tools/ride_ridges_blender.py) and shaded into pixel art in the rock and green of their region.

Run from the mod directory with python3 tools/ride_ridges.py [--out DIR] [ROAD ...], a road being such as khotan-yarkand."""
import json
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt, gaussian_filter, gaussian_filter1d, map_coordinates

sys.path.insert(0, str(Path(__file__).resolve().parent))
import geo
from ride_scenery import OUT, bayer, hexes, noise, ramp
from ride_walk import blender

# Pixels to a unit of the ride, and how far the ground goes back: seen from 12 degrees up, it meets the sky at row 86 of 112.
K, DEEP = 2, 250
REACH = 100
HAZE = hexes("a49cc0")[0]
# Columns past a town over which its mountains sink to the plain; Ride Along overlaps neighbouring roads by as much. By the
# sea they sink sooner, and over the last columns before the shore they come down to it.
TAPER, SEA_TAPER, SHORE_TAPER = 150, 80, 60

SNOW = ramp("4f5a86 7482b0 a3add0 d6d8ea fff4e4", 7)
# Each region: its rock from shade to sun; `band`, another stone laid in it and how much of it; `plant` and how far it covers
# the slopes (`grow`) below the tree line; `foot`, the ground at their feet; how sharply water has cut it; how low the
# nearer ground is held; how high it stands; the height in metres where snow lies; and its lines of foothills, each a height,
# a distance and a width. A `belt` sets the high range back behind the foothills, `behind` gives it another region's rock.
LOOKS = {
    # The wet green hills round the Sichuan basin.
    "sichuan": dict(at=[(104, 30.5), (105.5, 32), (106.5, 32.8)], rock="2a2f45 5f6068 84807a aaa28e e2dab8", plant="1c2c40 24423f 33593f 4c7440 74923f a4b050 d2cc6c", grow=1,
                    foot="26403f 3c5e40 5e7f42 8ca04c bcc062", cut=.7, low=.35, belt=.36, snow=4100, tall=56, near=[(27, 16, 14), (40, 38, 20)]),
    # The Qinling range south of Chang'an.
    "qinling": dict(at=[(108, 33.9), (107, 33.4)], rock="292c44 50526a 7c7880 aaa094 dccfae", plant="1f2c40 2c4742 46603f 6c7c42 9a9a4c c8b862", grow=.72,
                    foot="35483f 54663f 7c8646 aaa656 d2c472", cut=.95, low=.35, snow=3700, near=[(24, 30, 20)]),
    # Hills of yellow loess, stepped into fields.
    "loess": dict(at=[(105, 35.4), (107, 34.8), (110.5, 35), (113.5, 35.5)], rock="3a2c40 6a4c4c 9a7352 c49a62 e4c07c f6dea4", plant="34403c 566044 7c7e48 a89c56 d0bc6c", grow=.42,
                  foot="54503f 7c7046 a8925a d0b46e eed08c", cut=1.0, low=.5, snow=4300, near=[(24, 24, 18), (34, 48, 22)], terrace=8),
    # The Qilian range above the Hexi corridor.
    "hexi": dict(at=[(94.5, 40.4), (97, 40), (100, 38.9), (93, 37.3), (102.5, 38), (103, 36.6)], rock="2a2843 4c4560 776676 a48c80 ccb290 ecd8b0", band=("3a2f48 6e5464 9a7468 c49a78 e6c698", .2), plant="42484c 666450 90865a bca86a dcc886", grow=.22,
                 foot="50485a 7a6a60 a68e68 ccb07c e8d09a", cut=1.05, snow=4100, near=[(18, 36, 24)]),
    # The Flaming Mountains by Turpan, before the snows of the Tian Shan.
    "turfan": dict(at=[(91.8, 42.8), (88.2, 42.3)], rock="33203c 5a2c44 8a3d42 b8553f d97a48 eea05c fbc988", band=("3c2a48 6b3f50 9c5a4e c67f5c e2a673 f3c890 fce2b2", .75), plant="4a3848 e8c088", grow=0,
                   foot="5a3c4c 8a5650 ba7a56 dea068 f2c488", cut=1.1, low=.6, belt=.40, snow=1900, tall=72, behind=("pamir", .42), near=[(56, 30, 26)]),
    # The bare south face of the Tian Shan above Kucha, in red and buff beds.
    "kucha": dict(at=[(79, 40.6), (82, 41.6), (85.5, 42), (86.5, 42)], rock="30243f 5c3f54 8c5c5a b98264 dcaa78 f4d29c", band=("38243e 6a3a48 9c5248 c87a56 e8a874", .4), plant="4a4152 d3bb8a", grow=0,
                  foot="54425a 80605c ae8864 d4ae78 ecd096", cut=1.1, low=.3, snow=4000, near=[(26, 36, 24)]),
    # The bare north face of the Kunlun above the Taklamakan.
    "kunlun": dict(at=[(78.5, 37.6), (81, 36.8), (84, 37), (87, 38), (89.5, 39.4), (76.6, 38.8), (92, 39.6)], rock="2c2741 47395a 6e5168 97705f c0956a dfbb86 f3dba8", band=("3a2f48 594660 80606a a37c66 c49f78 dcc094 ecd9b0", .35), plant="4a4152 d3bb8a", grow=0,
                   foot="54465a 7c6460 a88a68 cfae7c e6cd98", cut=1.0, low=.30, snow=5700, near=[(17, 40, 26)]),
    # The yardangs and grey ranges of the Lop desert.
    "lop": dict(at=[(88, 40.7), (92, 40.7), (94, 41.6)], rock="302a44 5a4c60 88736e b49a80 d8c098 f0dfb8", band=("3a3048 6c5664 9c7e74 c8a884 e8cea0", .5), plant="4a4152 d3bb8a", grow=0,
                foot="5a4c5c 867268 b2987a d6bc92 ecd8ae", cut=.9, low=.45, tall=52, snow=4400, near=[(18, 28, 22)]),
    # Granite and glaciers of the Pamirs.
    "pamir": dict(at=[(75.3, 38.4), (74.5, 39.7), (76, 40.2), (73, 37.2), (75.3, 37.3)], rock="262a45 3d4160 5d5c78 827a88 a89a96 cdbba6 ecdabc", band=("2c2c46 48455f 6a6072 8c7a7c b09a8c d0b89c e8d2b0", .25), plant="3c4456 5a6058 7e7d5c a69c68 ccbc80", grow=.15,
                  foot="4a4a60 6c6864 928a6a baac78 dccb94", cut=1.1, low=.30, snow=3700, near=[(19, 36, 26)]),
    # The dark walls of the Karakoram.
    "karakoram": dict(at=[(74.5, 36), (74, 35.2), (75.6, 36.6)], rock="20243e 383a56 58546c 7e7480 a8988e d4bea0", band=("2a2a44 4c4660 746676 9e8a84 c8ae96", .2), plant="34443f 54603f 7e7c4c aa9c5e", grow=.2,
                      foot="40435a 64625f 8c8464 b4a474 d8c692", cut=1.3, low=.45, tall=74, snow=4000, near=[(26, 30, 22)]),
    # The north side of the Tian Shan: spruce and summer pasture under the snow.
    "tianshan": dict(at=[(76, 42.4), (73, 42.8), (78, 42.3), (76, 41.4), (71, 42.7)], rock="262a45 454964 6a6a80 948c8e bfb09c e6d6b4", plant="1e3044 2a4a48 416646 66834a 969e52 c6bc68", grow=.62, tree=3300,
                     foot="38503f 587046 869050 b4b05c dccc78", cut=1.05, low=.35, snow=3500, near=[(24, 26, 18), (30, 44, 20)]),
    # Dry hills with a little grass round Samarkand and Ferghana.
    "sogdia": dict(at=[(71, 40.8), (69, 40.8), (68.3, 40.1), (66.2, 39.8), (67, 38.6), (69.3, 41.5), (73, 41)], rock="2e2843 524560 806670 b08a78 d6b288 f2d8a8", plant="444a46 6a6a4a 968a54 c0aa66 e0ca84", grow=.40,
                   foot="50504e 787050 a49258 ccb46c e8d08a", cut=1.0, low=.35, snow=3500, near=[(24, 30, 22)]),
    # The slate and brown of the Hindu Kush.
    "hindukush": dict(at=[(69.8, 35.8), (71, 36.8), (71.3, 34.4), (69, 34.4), (69.5, 36.5)], rock="25273f 443f58 6c5c6c 987e76 c4a486 e8cca4", band=("302a44 584860 8a6a6a b8907a deba94", .25), plant="3a4448 5c6248 868050 b4a060", grow=.22,
                      foot="4a4858 726860 9e8a66 c8ac76 e6cc94", cut=1.15, low=.35, tall=70, snow=3900, near=[(22, 32, 22)]),
    # The red cliffs of Bamiyan.
    "bamiyan": dict(at=[(67.8, 35.2)], rock="32233f 5c3a4e 8e5450 bc7858 dea26e f6cc96", band=("3c2a48 704a58 a26a5e cc9470 eabe90", .55), plant="4a4a46 7a704e b09a5c", grow=.12,
                    foot="54465a 80665a ae8a60 d6b074 eed092", cut=1.15, low=.35, snow=4000, near=[(34, 28, 22)]),
    # Violet and rose hills of Khorasan.
    "khorasan": dict(at=[(60.5, 36.6), (62, 35.6), (57, 36.2), (62, 37), (64, 36.6), (67, 37.1), (64, 38.4)], rock="2f2a45 4a3f5c 6d5466 94696a b9826d d8a27c efc493", band=("3a2f4a 62485e 8c6268 b48670 dcae86", .3), plant="444a4c 66684c 90865a b8a468", grow=.25,
                     foot="544a5a 7c6c5e a88e62 d0b070 ecce8a", cut=1.0, low=.4, snow=3300, near=[(22, 30, 22)]),
    # Bare tawny ranges from Herat to the Sulaiman.
    "kandahar": dict(at=[(64.5, 33), (67, 32.4), (69.8, 32), (69, 28), (73, 31)], rock="33283f 5e4654 90695c bf936a e2bd84 f8e0ac", band=("3e2c42 6e4a50 a0705a cc9c6e eac692", .4), plant="4a4a48 b0a060", grow=.08,
                     foot="5c4c56 8a705c b89668 dcbc80 f2d89e", cut=1.1, low=.4, snow=3600, near=[(24, 32, 22)]),
    # The folded limestone of the Zagros.
    "zagros": dict(at=[(48, 34.6), (46.5, 34.2), (50, 32.3), (52.3, 30.4), (53, 31), (52, 29.2), (48.5, 33)], rock="312c48 5a5068 8a7a7c b8a48e dccaa8 f6ead0", band=("3a3048 6c5864 9e8274 caa886 e8cea4", .5), plant="3e4a46 626648 8e8652 baa866", grow=.28,
                   foot="565058 80745e ac9a68 d2be80 eed89e", cut=1.0, low=.4, snow=3500, fold=46, near=[(24, 32, 22)]),
    # Rust and cream ranges of the Persian desert.
    "kerman": dict(at=[(56, 31.3), (56.5, 29), (54, 32.4), (51.4, 34)], rock="33263f 5e4050 906058 bf8a68 e2b684 f8dcae", band=("402c42 784650 ae6856 d89668 f2c48e", .6), plant="4a4648 a89860", grow=.05,
                   foot="5e4c56 8c705e ba9668 debc80 f4daa0", cut=1.15, low=.45, snow=3500, near=[(24, 32, 22)]),
    # Red ochre and green hills of Azerbaijan, with the Alborz.
    "atropatene": dict(at=[(47.8, 36.8), (46, 38), (50.3, 36), (44.5, 38.5)], rock="30253f 5a3c50 8c5a54 ba805e dcaa76 f4d29c", band=("34343f 5c5c4e 8a8658 b6aa6a dccc8c", .45), plant="38463f 5a6844 868650 b4a862", grow=.4,
                       foot="46503f 6e7046 9c9054 c8b268 e6ce86", cut=1.0, low=.4, snow=3000, near=[(24, 30, 22)]),
    # Low tan country along the two rivers, the Zagros faint beyond.
    "rivers": dict(at=[(44, 33), (46, 31.3), (42, 34.3), (40, 35.4), (46.5, 32.3)], rock="38304a 645464 947c74 c0a484 e0c89e f4e4c0", plant="4a5048 74704e a4965c", grow=.15,
                   foot="605260 8c7a68 b89e74 d8c08c eed8a6", cut=.75, low=.4, belt=.42, tall=44, snow=3300, haze=.6, near=[(14, 34, 24)]),
    # Grass and dark lava of the Armenian highland.
    "armenia": dict(at=[(41.5, 39.6), (38.8, 39.6)], rock="282740 4a4056 746068 a08474 c8aa86 e8d0a6", plant="30443f 506440 7e8248 aea256 d6c470", grow=.6,
                    foot="42543f 687246 98904e c4ae60 e4ca7c", cut=.85, low=.4, snow=2850, near=[(24, 28, 22)]),
    # Wet forest above the Black Sea and the Marmara.
    "pontus": dict(at=[(39.9, 40.7), (30, 40.6)], rock="292e44 50586a 7c807e aca690 dcd2ac", plant="182a3e 20403f 2f583f 4a7040 768c42 aaa852", grow=.95,
                   foot="26433f 40603f 688042 98a04c c4bc60", cut=.85, low=.4, snow=2900, tall=60, near=[(26, 20, 16), (36, 42, 20)]),
    # The gold steppe and pale tuff of Anatolia.
    "anatolia": dict(at=[(33, 38.4), (31, 39.2), (34.7, 38.6), (32, 38)], rock="342c46 605266 927c78 c0a68a e2cea6 f8ecca", plant="48503f 706e46 9e9050 ccb464 eace80", grow=.6,
                     foot="585440 847648 b49a58 dabc6e f2d88c", cut=.8, low=.45, snow=2600, tall=58, near=[(22, 28, 22)]),
    # Grey limestone and pine of the Taurus.
    "taurus": dict(at=[(35.3, 37.3), (34, 37.4), (36.2, 36.7)], rock="2a2c46 505268 7e7c86 aca69c d8cfb6 f6eed6", plant="203440 2f4a42 4c6442 788048 aaa256", grow=.62,
                   foot="3c4c40 62684a 92905a c0b270 e2ce8c", cut=1.05, low=.4, snow=2600, near=[(26, 28, 20)]),
    # Olive hills and pale limestone of the Levant.
    "levant": dict(at=[(35.5, 33.3), (35.9, 35), (35.3, 32.2), (36.9, 36)], rock="332e48 625869 948482 c4b094 e6d4b0 faeed0", plant="303f42 4a5c46 707848 a09a56 ccbc70", grow=.55,
                   foot="4c5446 767250 a69a62 d0bc7a ecd698", cut=.8, low=.45, snow=2900, tall=58, near=[(24, 28, 20)]),
    # The pale desert round Palmyra.
    "palmyra": dict(at=[(38.3, 34.4), (39.4, 34.9), (38.2, 35.9), (37, 33.9), (36.6, 33.4)], rock="372d48 685464 9c7e74 caa684 e8cca0 faeac6", band=("402e48 785a62 ac8470 d6ae84 f0d6a8", .45), plant="50504e b0a468", grow=.08,
                    foot="645460 927c6a c0a478 e0c690 f4dea8", cut=.85, low=.5, snow=3200, tall=52, near=[(20, 32, 22)]),
    # The rose sandstone of Petra.
    "petra": dict(at=[(35.6, 30.6), (36, 31.6)], rock="35203c 642f46 98484a c66e56 e69c72 fac69a", band=("40284a 7a4458 b06a62 daa07e f4cca2", .65), plant="4a4a48 a09058", grow=.06,
                  foot="60405a 905e5c c08a68 e2b482 f6d4a2", cut=1.15, low=.5, snow=3200, tall=58, near=[(36, 30, 22)]),
    # The low bare hills of Sinai.
    "sinai": dict(at=[(33.4, 31), (31, 31)], rock="3a2e48 6c5264 a27c70 d0a67e eccc9c fceac2", band=("44304a 7e5a60 b2846c dcb084 f4d8a8", .4), plant="50504e b0a468", grow=.05,
                  foot="68545e 98806a c6aa7a e6ca94 f8e2ac", cut=.95, low=.5, tall=46, snow=3200, near=[(18, 32, 22)]),
    # Forest gorges of Kham below pasture and snow.
    "kham": dict(at=[(101.7, 30), (103, 30), (99.8, 30.1), (98.4, 30.6)], rock="25294a 444860 6c6a7c 988e8c c4b49c ead8b4", plant="18293e 224342 38583f 5c7440 8e9048 c0ae5c", grow=.75, tree=4400,
                 foot="2f463f 4c643f 788046 a89c54 d2be70", cut=1.15, low=.4, tall=72, snow=4500, near=[(30, 22, 16), (38, 42, 20)]),
    # Tawny swells and far snows of the Tibetan plateau.
    "tibet": dict(at=[(90.5, 30.2), (93, 30.6), (95.5, 31.2), (96, 33), (91.5, 31.3)], rock="2d2844 524360 806470 ae8a78 d6b48a f2daaa", band=("38304a 62506a 907478 bc9c84 e0c69c", .25), plant="46483f 6c6846 988a50 c4ae62 e4cc80", grow=.5, tree=5400,
                  foot="545240 807248 ae9656 d4b66c eed288", cut=.85, low=.4, tall=60, snow=5250, near=[(22, 28, 22)]),
    # Pasture round the Blue Lake.
    "amdo": dict(at=[(100, 36.7), (101.5, 36.8), (98.5, 35.6), (94, 36.5), (97.8, 34.6)], rock="2b2a45 4e4a62 7a6e7a a8968a d2bc9a f0deb6", plant="2f443f 4c643f 788446 aaa452 d4c26a", grow=.75, tree=4500,
                 foot="42543f 687446 98944e c6b260 e6ce7c", cut=.8, low=.4, tall=58, snow=4500, near=[(22, 26, 20)]),
    # The great peaks of the Himalaya.
    "himalaya": dict(at=[(87, 28.6), (86, 28.9), (88.3, 29.1), (85.6, 28.2)], rock="22253f 3c3c58 605870 8c7c80 baa592 e2caa6", band=("2c2944 524860 806a72 ae9080 d8ba94", .2), plant="34443f 56603f 867e4a b6a25a", grow=.2,
                     foot="4c4858 766a5c a48c62 ceb072 eace8e", cut=1.25, low=.3, tall=78, snow=4700, near=[(20, 28, 20)]),
    # The jungle hills under the Himalaya, whose snows float far off over the plain of the Ganges.
    "ganges": dict(at=[(84.5, 26.8), (81, 26.6), (77.6, 29.2), (77.5, 27.8), (75, 31.7), (85.2, 27), (82.5, 25.5), (87, 24)], rock="2c2f4a 4e5270 7a7a92 a8a2ae d8cec8", plant="1a2e3f 25483f 3a643f 5e7e42 92984a c4b45e", grow=1, tree=2600,
                   foot="2c4a3f 48683f 768644 a8a44e d2c066", cut=.85, low=.5, belt=.45, tall=52, snow=3600, haze=.52, near=[(16, 16, 14), (26, 36, 20)]),
    # Dry forest on the hills south of the Ganges.
    "magadha": dict(at=[(84.3, 25.1), (83.6, 25.4), (82.2, 25.1)], rock="33283f 60484f 926c5a c0966a e2c088", plant="24383f 38523f 5a6c40 8c8a46 bcaa58", grow=.72,
                    foot="3f4f3f 647040 949048 c4b05a e4cc76", cut=.75, low=.5, tall=30, snow=5000, near=[(18, 22, 16), (26, 42, 20)]),
}


def coast_roads():
    """The fractions of each road along the sea, from COAST_ROADS in ride.js: {"a>b": [[from, to], ...]}."""
    text = (Path(__file__).resolve().parent.parent / "ride.js").read_text()
    literal = re.search(r"const COAST_ROADS = (\{.*?\});", text, re.S).group(1)
    roads = json.loads(re.sub(r"(?<![\d])\.(\d)", r"0.\1", re.sub(r"([{,]\s*)(\w+):", r'\1"\2":', literal)))
    return {k: v.get("sea", [[0, 1]]) for k, v in roads.items()}


def ridged(shape, size, seed, octaves):
    """Sharp-crested noise in [0, 1]: each octave folds the smooth noise at zero into a crease."""
    total, amp, weight, norm = np.zeros(shape), 1.0, np.ones(shape), 0.0
    for o in range(octaves):
        n = (1 - np.abs(noise(shape, size / 2 ** o, seed + o))) ** 2 * weight
        weight = np.clip(n * 1.6, 0, 1)
        total += n * amp
        norm += amp
        amp *= 0.5
    return total / norm


def gullies(z, wave, deep, seed):
    """Cuts gullies `wave` pixels apart that run down every slope and keep their spurs sharp: stripes laid along the fall
    of the ground, blended over scattered points."""
    rows, cols = z.shape
    gy, gx = np.gradient(gaussian_filter(z, wave * .22))
    slope = np.hypot(gx, gy) + 1e-6
    sx, sy = -gy / slope, gx / slope
    cell = wave * 1.1
    y, x = np.mgrid[0:rows, 0:cols].astype(float)
    cy, cx = np.floor(y / cell).astype(int), np.floor(x / cell).astype(int)
    rng = np.random.default_rng(seed)
    shift = rng.random((rows // int(cell) + 8, cols // int(cell) + 8, 2))
    c, s = np.zeros_like(z), np.zeros_like(z)
    for j in (-1, 0, 1):
        for i in (-1, 0, 1):
            a = shift[(cy + j) % shift.shape[0], (cx + i) % shift.shape[1]]
            dy, dx = y - (cy + j + a[..., 0]) * cell, x - (cx + i + a[..., 1]) * cell
            w = np.exp(-(dx * dx + dy * dy) / (cell * cell) * 2.6)
            phase = (dx * sx + dy * sy) * 2 * np.pi / wave
            c += np.cos(phase) * w
            s += np.sin(phase) * w
    crest = c / (np.hypot(c, s) + 1e-3)
    # A spur is a crease, a gully a smooth bed.
    shape = 1 - np.sqrt(np.clip((1 - crest) / 2, 0, 1)) * 2
    return z + shape * deep * wave * np.clip(slope / .55, 0, 1) ** 1.2


def terrain_beside(edge, terrain, box):
    """Heights in metres up to 270 km beside the road, on whichever side has the higher ground."""
    west, east, north, south = box
    pts = np.array(edge["pts"])[:, :2]
    dist = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
    width = 768 + min(1500, max(120, round(edge["km"])))
    u = np.linspace(0, dist[-1], width - 768)
    centre = gaussian_filter1d(np.stack([np.interp(u, dist, a) for a in pts.T]), 40, axis=1)
    x, y = np.pad(centre, ((0, 0), (384, 384)), mode="edge")
    axis = pts[-1] - pts[0]
    dx, dy = axis / max(1, np.linalg.norm(axis))
    along = (np.arange(width) - np.clip(np.arange(width), 384, width - 385)) / 3
    depth = np.linspace(0, REACH, DEEP // K)[:, None]

    def side(s):
        lon, lat = geo.to_geo(x + dx * along + s * dy * depth, y + dy * along - s * dx * depth)
        return map_coordinates(terrain, [(lat - north) / (south - north) * (terrain.shape[0] - 1),
                                         (lon - west) / (east - west) * (terrain.shape[1] - 1)],
                               order=1, mode="nearest", output=float).clip(min=0)
    return max((side(1), side(-1)), key=lambda v: np.percentile(v - v[:1], 90))


def carve(edge, terrain, box, look, coast):
    """The ground in pixels, a row for each pixel away from the viewer, and the same ground in metres."""
    shore, towns = coast.get(f"{edge['a']}>{edge['b']}", []), {t for road in coast for t in road.split(">")}
    L = LOOKS[look]
    metres = terrain_beside(edge, terrain, box)
    rows, width = metres.shape
    # Foothills too small for the grid need room before the high range.
    room = L.get("belt", 0)
    metres = metres[((np.arange(rows) / rows - room) / (1 - room) * rows).clip(0, rows - 1).astype(int)]
    seed = sum(map(ord, edge["a"] + edge["b"]))
    before, after = 384 - np.arange(width), np.arange(width) - (width - 385)
    ends = np.where(before > after, *[SEA_TAPER if edge[k] in towns else TAPER for k in "ab"])
    # The flanks start down before the town and reach the plain just past it, no two spurs at the same place.
    lead = min(64, (width - 768) / 5)
    flank = np.clip((np.maximum(before, after) + lead) / (ends + lead), 0, 1)
    sink = 1 - flank ** 1.5 * (2.5 - 1.5 * flank)
    for a, b in shore:
        c0, c1 = 384 + a * (width - 768), 384 + b * (width - 768)
        off = np.clip(np.maximum(c0 - np.arange(width), np.arange(width) - c1) / SHORE_TAPER, 0, 1)
        sink = sink * off ** 2 * (3 - 2 * off)
    away = np.arange(rows)[:, None] / rows
    massif = gaussian_filter(metres, (3.5, 6))
    base = gaussian_filter1d(massif[0], 48)
    # The nearer ground is held low, so foothills stand before the high range and not in its way.
    back = np.clip((away - room - .10) / .55, 0, 1)
    rise = np.maximum(0, massif - base * .92) * np.clip((away - room) / .12, 0, 1) * (L.get("low", .3) + (1 - L.get("low", .3)) * back ** 2 * (3 - 2 * back))
    # Every road fills the sky with its own highest ground, lower roads a little less.
    top = np.percentile(rise.max(0), 97)
    tall = L.get("tall", 66) * np.tanh(np.percentile((massif - base * .92).max(0), 97) / 1500) * min(1, (width - 768 + 200) / 420) ** .5
    z = rise * tall / max(top, 1)
    foot = np.clip(gaussian_filter1d((z * sink).max(0), 14, mode="nearest") / 26, 0, 1)
    foot = foot ** 2 * (3 - 2 * foot)
    hills = (13 + 7 * noise((1, width), (1, 150), seed + 8)[0] + 4 * noise((1, width), (1, 46), seed + 9)[0]) * np.sqrt(sink)
    at = np.mgrid[0:DEEP, 0:width * K] / K
    big = lambda a: map_coordinates(a, [at[0].clip(0, rows - 1), at[1].clip(0, width - 1)], order=3, mode="nearest")
    z, sunk = big(z) * K, np.repeat(sink, K)
    high = z / K
    # Summits and passes, then the foothills before them.
    crest = ridged(z.shape, 96 * K * min(1, (width - 768 + 300) / 600), seed, 3)
    z = z * (.36 + 1.05 * crest)
    z *= min(3, tall * K / max(1, np.percentile((z * sunk).max(0)[384 * K:-384 * K], 96)))
    y = np.arange(DEEP)[:, None] / K
    # Foothills run beside the road in long lines, each wandering and rising and falling on its own.
    hill = np.zeros_like(z)
    for i, (h, back, wide) in enumerate(L["near"]):
        way = lambda size, k: noise((1, z.shape[1]), (1, size * K), seed + 21 + 7 * i + k)[0]
        line, crown = back + wide * .5 * way(70, 0), h * (.74 + .34 * way(110, 1) + .18 * way(34, 2))
        hill = np.maximum(hill, crown * K * np.clip(1 - np.abs(y - line) / wide, 0, 1) ** .85)
    z = np.maximum(np.maximum(z, 0), hill * np.repeat(foot, K))
    # Whatever would still reach past the frame is bent under it, never cut.
    room = (100 - 26 * y / y[-1]) * K
    z = np.where(z > room * .75, room * (.75 + .25 * np.tanh((z / room - .75) / .25)), z)
    for i, (wave, deep) in enumerate(((64, .15), (30, .13), (14, .105), (7, .075))):
        z = gullies(z, wave, deep * L["cut"] * (1.1 - .45 * y / y[-1]), seed + 31 * i)
    if "terrace" in L:
        step = L["terrace"]
        z = z * .25 + .75 * step * (np.floor(z / step) + np.clip((z / step) % 1 * 3 - 2, 0, 1))
    z = np.maximum(z, 0) * sunk
    if L["grow"] > .7:
        # Tree crowns.
        z += np.clip(noise(z.shape, 3.2, seed + 77) * 5, -1, 2.2) * np.clip(z / 6, 0, 1) * np.clip(1.5 - y / y[-1] * 1.6, .15, 1)
    plain = -(1 - np.repeat(foot, K)) * (27 - np.repeat(hills, K)) * K * (y / y[-1])
    ground = z + plain
    # The front edge hangs down, so no sky shows under it.
    ground[0] = -60
    return ground, big(metres), z


def shade(d, metres, z, look, name):
    """Steps each pixel's light through its region's palettes."""
    L = LOOKS[look]
    g = {k: v.astype(float) for k, v in np.load(d).items()}
    solid = g["id"][..., 3] > .5
    n, pos = g["normal"][..., :3], g["pos"][..., :3]
    ao, sun = g["ao"][..., 0], np.clip(g["sun"][..., 0], 0, 1)
    seed = sum(map(ord, name))
    H, W = solid.shape
    dither, grain = bayer((H, W)), noise((H, W), 1.3, seed)
    j, i = pos[..., 1].round().astype(int).clip(0, DEEP - 1), pos[..., 0].astype(int).clip(0, W - 1)
    up, alt, away = z[j, i], metres[j, i], pos[..., 1] / DEEP
    light = .30 * ao * (.55 + .45 * n[..., 2]) + .66 * sun
    patch = noise((H, W), 14, seed + 3)
    lv = light + dither * .11 + grain * .03 + patch * .06

    def pick(pal):
        return pal[np.clip(lv * len(pal), 0, len(pal) - 1).astype(int)]
    c = pick(ramp(L["rock"], 7))
    if "band" in L:
        # Beds of another stone run through the range, a little bent, or folded.
        band, share = L["band"]
        bed = pos[..., 2] + 16 * noise((H, W), (900, 260), seed + 5) + 4 * noise((H, W), 30, seed + 6) + pos[..., 1] * .16
        bed += L.get("fold", 0) * np.sin(pos[..., 0] * .017 + pos[..., 1] * .01 + seed)
        beds = noise((H, 1), 5, seed + 7)[:, 0]
        c = np.where((beds[np.floor(bed).astype(int) % H] > .55 - share)[..., None], pick(ramp(band, 7)), c)
    behind = np.zeros_like(solid)
    if "behind" in L:
        # A second range of other rock stands behind the first.
        behind = pos[..., 1] / DEEP + .03 * noise((H, W), 24, seed + 9) > L["behind"][1]
        c = np.where(behind[..., None], pick(ramp(LOOKS[L["behind"][0]]["rock"], 7)), c)
    flat = n[..., 2]
    plant, foot = ramp(L["plant"], 7), ramp(L["foot"], 6)
    if L["grow"]:
        green = (flat + .25 * patch + .12 * grain > 1.02 - .85 * L["grow"]) & (alt < L.get("tree", 3600) + 500 * patch) & ~behind
        c = np.where(green[..., None], pick(plant), c)
    # Fans of gravel and grass spread at the foot.
    ragged = 14 * dither + 5 * grain
    fan = (up < 9 + 9 * patch + ragged) | ((up < 22 + 12 * patch + ragged) & (flat > .86) & ~behind)
    c = np.where(fan[..., None], pick(foot), c)
    snow = (alt + (up - 60) * 14 + 420 * patch + 260 * grain > L["snow"]) & (flat + .10 * grain + .12 * n[..., 0] > np.where(behind, .26, .42)) & (up > 30) & (behind | ("behind" not in L))
    c = np.where(snow[..., None], pick(SNOW), c)
    # Air between, in steps, so each range stands clear of the one behind it.
    far = np.clip(np.floor(np.clip(away * 1.1 - .14, 0, 1) * 9 + dither), 0, 9) / 9
    c = c + (HAZE - c) * (L.get("haze", .40) * far ** 1.4)[..., None]
    out = np.zeros((H, W, 4))
    out[..., :3], out[..., 3] = c, solid * 255
    y = np.where(solid, pos[..., 1], 1e5)
    # The sun catches each crest, where the ground breaks off and does not just lie flat.
    above, below = np.roll(y, 1, 0) - y, y - np.roll(y, -1, 0)
    edge = solid & (above > 14) & (above > 3 * np.abs(below))
    edge[0] = False
    out[edge, :3] = np.minimum(255, out[edge, :3] * 1.10 + 10)
    return out


def region(edge):
    """The look of the region whose heart lies nearest the middle of the road."""
    lon, lat = geo.to_geo(*np.array(edge["pts"])[:, :2].mean(0))
    return min(LOOKS, key=lambda k: min(np.hypot((lon - a) * .8, lat - b) for a, b in LOOKS[k]["at"]))


def packed(px):
    """The picture in 256 colours. Clear pixels beside it keep its colour, or scaling would draw a dark rim round it."""
    solid = px[..., 3] > 0
    rgb = px[..., :3].round().clip(0, 255).astype(np.uint8)
    few = Image.fromarray(rgb[solid][None]).quantize(224, Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    colours = np.array(few.getpalette()[:224 * 3], np.uint8).reshape(-1, 3)
    index = np.zeros(solid.shape, np.uint8)
    index[solid] = np.asarray(few)[0]
    dist, (iy, ix) = distance_transform_edt(~solid, return_indices=True)
    rim = ~solid & (dist < 3)
    edge = Image.fromarray(rgb[iy, ix][rim][None]).quantize(31, dither=Image.Dither.NONE)
    index[~solid] = 255
    index[rim] = 224 + np.asarray(edge)[0]
    clear = np.array(edge.getpalette()[:31 * 3], np.uint8)
    full = np.zeros((256, 3), np.uint8)
    full[:len(colours)], full[224:224 + len(clear) // 3], full[255] = colours, clear.reshape(-1, 3), HAZE
    im = Image.fromarray(index, "P")
    im.putpalette(full.ravel().tolist())
    return im, bytes([255] * 224 + [0] * 32)


def one(job):
    edge, where, out, coast, reuse = job
    name = f"{edge['a']}-{edge['b']}"
    look = region(edge)
    where = Path(where)
    ground, metres, z = carve(edge, *geo.elevation(), look, coast)
    np.save(where / f"{name}-ground.npy", ground.astype(np.float32))
    if not reuse or not (where / f"{name}.npz").exists():
        run = subprocess.run([blender(), "-b", "--factory-startup", "-t", "2", "--python-exit-code", "1", "-P",
                              str(Path(__file__).with_name("ride_ridges_blender.py")), "--", str(where), name],
                             stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
        if run.returncode:
            return f"{name}: {run.stderr}"
    px = shade(where / f"{name}.npz", metres, z, look, name)
    im, clear = packed(px)
    im.save(Path(out) / f"ridge-{name}.png", transparency=clear, optimize=True)


def build(only=(), out=OUT, passes=None):
    net, coast = json.loads((geo.GEO / "network.json").read_text()), coast_roads()
    edges = [e for e in net["edges"] if not e["sea"] and (not only or f"{e['a']}-{e['b']}" in only)]
    with tempfile.TemporaryDirectory() as scratch, ProcessPoolExecutor(6) as pool:
        failed = [r for r in pool.map(one, [(e, passes or scratch, str(out), coast, bool(passes)) for e in edges]) if r]
    if failed:
        sys.exit("\n".join(failed))


if __name__ == "__main__":
    args = sys.argv[1:]
    given = {}
    for key in ("--out", "--passes"):
        if key in args:
            at = args.index(key)
            given[key[2:]] = args[at + 1]
            del args[at:at + 2]
    build(args, **given)
