"""The map's frame and projection, and the prepared geographic data in tools/geo/.

Mercator keeps every shape true, so the Caspian, the Ganges plain and the Bosphorus look as they do in an atlas.
x runs east, y runs south, both in map pixels."""
import json
import math
from pathlib import Path

import numpy as np

GEO = Path(__file__).resolve().parent / "geo"

LON0, LON1 = 25.5, 114.5
LAT0, LAT1 = 21.0, 47.5
W = 2900


def merc(lat):
    return np.log(np.tan(np.pi / 4 + np.radians(lat) / 2))


K = W / math.radians(LON1 - LON0)  # map pixels per radian
TOP = float(merc(LAT1))
H = round(K * (TOP - float(merc(LAT0))))


def to_map(lon, lat):
    lon, lat = np.asarray(lon, float), np.asarray(lat, float)
    return K * np.radians(lon - LON0), K * (TOP - merc(lat))


def to_geo(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float)
    return LON0 + np.degrees(x / K), np.degrees(2 * np.arctan(np.exp(TOP - y / K)) - np.pi / 2)


def km_per_px(lat):
    return 6371.0 * math.cos(math.radians(lat)) / K


def elevation():
    z = np.load(GEO / "elev.npz")
    return z["alt"], tuple(z["box"])


def environment():
    z = np.load(GEO / "env.npz")
    return z["rgb"], tuple(z["box"])


def rainfall():
    """Mean rain of each month in mm, [month, lat, lon], with the latitudes and longitudes of its rows and columns."""
    z = np.load(GEO / "rain.npz")
    return z["rain"], z["lat"], z["lon"]


def vectors():
    return json.loads((GEO / "vectors.json").read_text())
