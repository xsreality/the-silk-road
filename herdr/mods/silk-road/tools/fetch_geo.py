#!/usr/bin/env python3
"""Downloads the public-domain geographic data once, crops it to the map's frame and writes tools/geo/.

Elevation: NOAA ETOPO1 (1 arc-minute), through the CoastWatch ERDDAP server.
Coasts, lakes, rivers, regions, modern roads: Natural Earth 1:10m vectors. Ground colour: Natural Earth II 1:50m
raster. Roman roads: Itiner-e (de Soto et al. 2025, CC BY 4.0), as simplified in Zenodo record 24136590.
The build reads only tools/geo/, so it never needs the network. Run: tools/.venv/bin/python tools/fetch_geo.py"""
import json
import urllib.parse
import urllib.request
import zipfile

import numpy as np
from PIL import Image
from scipy.io import netcdf_file

from geo import GEO, LAT0, LAT1, LON0, LON1

RAW = GEO / "raw"
PAD = 1.0  # degrees kept around the frame, so shapes run off its edges cleanly
BOX = (LON0 - PAD, LON1 + PAD, LAT0 - PAD, LAT1 + PAD)
NE = "https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson"
ETOPO = ("https://coastwatch.pfeg.noaa.gov/erddap/griddap/etopo180.nc?"
         "altitude%5B({}):1:({})%5D%5B({}):1:({})%5D").format(BOX[2], BOX[3], BOX[0], BOX[1])
NE2 = "https://naciscdn.org/naturalearth/50m/raster/NE2_50M_SR_W.zip"
ITINERE = "https://zenodo.org/api/records/24136590/files/roads.geojson/content"
OVERPASS = "https://overpass-api.de/api/interpreter"
# The Great Wall in OpenStreetMap, every dynasty's, inside the frame.
WALL_QUERY = ('[out:json][timeout:170];(way["historic"~"citywalls|wall|fortification"]["name"~"长城|Great Wall"]'
              '(35,90,43,115.5);way["barrier"="wall"]["name"~"长城|Great Wall"](35,90,43,115.5););out geom;')
GPCC = "https://downloads.psl.noaa.gov/Datasets/gpcc/full_v2020/precip.mon.ltm.0.25x0.25.v2020.nc"
LAYERS = ("ne_10m_land", "ne_10m_lakes", "ne_10m_lakes_historic", "ne_10m_rivers_lake_centerlines_scale_rank",
          "ne_10m_geography_regions_polys", "ne_10m_roads")

# Modern lakes the road never knew: the shrunken Aral (its old shore comes from the historic layer) and lakes made
# by dams and drainage canals since the 1950s.
MODERN = {"North Aral Sea", "South Aral Sea", "Barsakelmes Lake", "Aydar Ko‘l", "Sarygamysh Köli", "Lake Razazah"}
# Rivers Natural Earth lacks, traced from atlases: lon, lat downstream.
EXTRA_RIVERS = {
    "Kabul": [(68.35, 34.40), (68.9, 34.50), (69.17, 34.53), (69.77, 34.59), (70.45, 34.43), (70.9, 34.27),
              (71.36, 34.17), (71.65, 34.08), (71.98, 34.01), (72.24, 33.91)],
    "Murghab": [(64.9, 35.05), (63.9, 35.45), (63.33, 35.58), (62.92, 35.96), (62.3, 36.6), (61.9, 37.2),
                (61.83, 37.6), (61.9, 38.0)],
    "Lhasa": [(92.25, 30.15), (91.73, 29.88), (91.35, 29.67), (91.10, 29.64), (90.90, 29.45), (90.71, 29.33)],
}
REGIONS = {"Desert", "Basin", "Plateau", "Plain", "Range/mtn", "Lowland", "Geoarea", "Delta", "Valley", "Gorge",
           "Wetlands"}


def fetch(url, path):
    if path.exists() and path.stat().st_size > 0:
        return
    print("downloading", url)
    req = urllib.request.Request(url, headers={"User-Agent": "silk-road-map-build"})
    with urllib.request.urlopen(req) as r, open(path, "wb") as f:
        while chunk := r.read(1 << 20):
            f.write(chunk)


def clip(ring):
    """Sutherland-Hodgman: the part of a closed ring inside BOX."""
    x0, x1, y0, y1 = BOX
    edges = ((lambda p: p[0] >= x0, lambda a, b: cut_x(a, b, x0)), (lambda p: p[0] <= x1, lambda a, b: cut_x(a, b, x1)),
             (lambda p: p[1] >= y0, lambda a, b: cut_y(a, b, y0)), (lambda p: p[1] <= y1, lambda a, b: cut_y(a, b, y1)))
    pts = ring
    for inside, cut in edges:
        if not pts:
            break
        out, prev = [], pts[-1]
        for p in pts:
            if inside(p):
                if not inside(prev):
                    out.append(cut(prev, p))
                out.append(p)
            elif inside(prev):
                out.append(cut(prev, p))
            prev = p
        pts = out
    return pts


def cut_x(a, b, x):
    t = (x - a[0]) / (b[0] - a[0])
    return (x, a[1] + t * (b[1] - a[1]))


def cut_y(a, b, y):
    t = (y - a[1]) / (b[1] - a[1])
    return (a[0] + t * (b[0] - a[0]), y)


def polygons(geom):
    if geom["type"] == "Polygon":
        return [geom["coordinates"]]
    if geom["type"] == "MultiPolygon":
        return geom["coordinates"]
    return []


def lines(geom):
    if geom["type"] == "LineString":
        return [geom["coordinates"]]
    if geom["type"] == "MultiLineString":
        return geom["coordinates"]
    return []


def inside_box(pts):
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    return max(xs) >= BOX[0] and min(xs) <= BOX[1] and max(ys) >= BOX[2] and min(ys) <= BOX[3]


def rnd(pts):
    return [[round(p[0], 3), round(p[1], 3)] for p in pts]


def clipped_polys(features, keep=lambda p: True):
    out = []
    for ft in features:
        p = {k.lower(): v for k, v in ft["properties"].items()}
        if not ft["geometry"] or not keep(p):
            continue
        for poly in polygons(ft["geometry"]):
            rings = [clip([tuple(q[:2]) for q in r]) for r in poly]
            if len(rings[0]) < 3:
                continue
            out.append({"name": p.get("name_en") or p.get("name"), "kind": p.get("featurecla"),
                        "rank": p.get("scalerank"), "rings": [rnd(r) for r in rings if len(r) >= 3]})
    return out


def rainfall():
    """Mean rain of each month in mm (GPCC 1991-2020, 0.25°), cut to the frame: what keeps a desert a desert."""
    import h5py
    fetch(GPCC, RAW / "gpcc-ltm.nc")
    with h5py.File(RAW / "gpcc-ltm.nc", "r") as f:
        lat, lon, rain = f["lat"][:], f["lon"][:], f["precip"][:]
    lon = np.where(lon > 180, lon - 360, lon)
    rows = np.nonzero((lat >= BOX[2]) & (lat <= BOX[3]))[0]
    cols = np.nonzero((lon >= BOX[0]) & (lon <= BOX[1]))[0]
    rain = rain[:, rows][:, :, cols].astype(np.float32)
    rain[~np.isfinite(rain) | (rain < 0) | (rain > 5000)] = np.nan
    np.savez_compressed(GEO / "rain.npz", rain=rain, lat=lat[rows], lon=lon[cols])


def great_wall():
    """The Han, Qin and Ming walls from OpenStreetMap, as lines of lon, lat. The Jin walls far out in the steppe are left out."""
    path = RAW / "greatwall.json"
    if not path.exists():
        body = urllib.parse.urlencode({"data": WALL_QUERY}).encode()
        req = urllib.request.Request(OVERPASS, data=body, headers={"User-Agent": "silk-road-map-build"})
        with urllib.request.urlopen(req, timeout=200) as r:
            path.write_bytes(r.read())
    lines = []
    for way in json.loads(path.read_text())["elements"]:
        name = way.get("tags", {}).get("name", "")
        if "Jin" in name or "金" in name or len(way.get("geometry", [])) < 2:
            continue
        lines.append([[round(p["lon"], 4), round(p["lat"], 4)] for p in way["geometry"]])
    (GEO / "walls.json").write_text(json.dumps(lines, separators=(",", ":")))


def main():
    RAW.mkdir(parents=True, exist_ok=True)
    rainfall()
    great_wall()
    for layer in LAYERS:
        fetch(f"{NE}/{layer}.geojson", RAW / f"{layer}.geojson")
    fetch(ETOPO, RAW / "etopo.nc")
    fetch(NE2, RAW / "ne2.zip")
    fetch(ITINERE, RAW / "itinere-roads.geojson")

    with netcdf_file(RAW / "etopo.nc", mmap=False) as f:
        lat, lon, alt = f.variables["latitude"][:], f.variables["longitude"][:], f.variables["altitude"][:]
        alt = np.array(alt, dtype=np.int16)
    np.savez_compressed(GEO / "elev.npz", alt=alt, box=np.array([lon[0], lon[-1], lat[0], lat[-1]]))

    Image.MAX_IMAGE_PIXELS = None
    with zipfile.ZipFile(RAW / "ne2.zip") as z:
        name = next(n for n in z.namelist() if n.endswith(".tif"))
        with z.open(name) as f:
            im = Image.open(f)
            im.load()
    ppd = im.size[0] / 360
    crop = (round((180 + BOX[0]) * ppd), round((90 - BOX[3]) * ppd), round((180 + BOX[1]) * ppd), round((90 - BOX[2]) * ppd))
    rgb = np.asarray(im.crop(crop).convert("RGB"))
    box = [crop[0] / ppd - 180, crop[2] / ppd - 180, 90 - crop[3] / ppd, 90 - crop[1] / ppd]
    np.savez_compressed(GEO / "env.npz", rgb=rgb, box=np.array(box))

    load = lambda layer: json.loads((RAW / f"{layer}.geojson").read_text())["features"]
    land = clipped_polys(load("ne_10m_land"))
    lakes = clipped_polys(load("ne_10m_lakes"), lambda p: p.get("featurecla") != "Reservoir" and p.get("name") not in MODERN)
    lakes += clipped_polys(load("ne_10m_lakes_historic"))
    regions = clipped_polys(load("ne_10m_geography_regions_polys"), lambda p: p.get("featurecla") in REGIONS)
    rivers = []
    for ft in load("ne_10m_rivers_lake_centerlines_scale_rank"):
        p = {k.lower(): v for k, v in ft["properties"].items()}
        if not ft["geometry"] or p.get("featurecla") == "Canal" or "Canal" in str(p.get("name")):
            continue
        for ln in lines(ft["geometry"]):
            if len(ln) >= 2 and inside_box(ln):
                rivers.append({"name": p.get("name_en") or p.get("name"), "rank": p.get("scalerank"),
                               "kind": p.get("featurecla"), "pts": rnd(ln)})
    for name, pts in EXTRA_RIVERS.items():
        rivers.append({"name": name, "rank": 7, "kind": "River", "pts": [list(p) for p in pts]})
    # Old roads pull the traced roads onto their lines: Roman roads strongly, today's major roads (which mostly
    # follow the old routes across Asia) gently.
    roman = []
    for ft in json.loads((RAW / "itinere-roads.geojson").read_text())["features"]:
        p = ft["properties"]
        if p.get("certainty") == "Hypothetical":
            continue
        for ln in lines(ft["geometry"]):
            if len(ln) >= 2 and inside_box(ln):
                roman.append({"name": p.get("name"), "main": p.get("type") == "Main Road", "pts": rnd(ln)})
    modern = []
    for ft in load("ne_10m_roads"):
        p = ft["properties"]
        if not ft["geometry"] or (p.get("scalerank") or 99) > 7 or p.get("type") == "Ferry Route":
            continue
        for ln in lines(ft["geometry"]):
            if len(ln) >= 2 and inside_box(ln):
                modern.append({"rank": p.get("scalerank"), "pts": rnd(ln)})
    out = {"land": land, "lakes": lakes, "regions": regions, "rivers": rivers, "roman": roman, "modern": modern}
    (GEO / "vectors.json").write_text(json.dumps(out, separators=(",", ":"), ensure_ascii=False))
    print(f"land {len(land)}, lakes {len(lakes)}, regions {len(regions)}, rivers {len(rivers)}, "
          f"Roman roads {len(roman)}, modern roads {len(modern)}")


if __name__ == "__main__":
    main()
