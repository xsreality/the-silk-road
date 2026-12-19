#!/usr/bin/env python3
"""Looks up every place's coordinates and short description on Wikipedia (which takes them from Wikidata) and writes
geo/places.json.

Each place lists Wikipedia article titles to try, best first. A place without a title keeps the coordinates in
places.py: a stop on a lake shore, where the article would give the middle of the lake.
Run: tools/.venv/bin/python tools/gazetteer.py"""
import json
import math
import time
import urllib.error
import urllib.parse
import urllib.request

from geo import GEO
from places import PLACES

TITLES = {
    "luoyang": ["Luoyang"], "changan": ["Chang'an"], "tianshui": ["Tianshui"], "lanzhou": ["Lanzhou"],
    "wuwei": ["Wuwei, Gansu"], "zhangye": ["Zhangye"], "jiuquan": ["Jiuquan"], "jiayuguan": ["Jiayu Pass"],
    "dunhuang": ["Dunhuang"], "yumen": ["Yumen Pass"], "yangguan": ["Yang Pass"], "xining": ["Xining"],
    "riyue": ["Riyue Mountain", "Riyue Pass"], "dulan": ["Dulan County"], "yushu": ["Gyêgu", "Yushu City"],
    "nagqu": ["Nagqu"], "damxung": ["Damxung County"], "hami": ["Kumul", "Hami"], "turpan": ["Gaochang"],
    "karashahr": ["Karasahr", "Karashahr"], "korla": ["Korla"], "kucha": ["Kucha"], "aksu": ["Aksu City"],
    "kashgar": ["Kashgar"], "loulan": ["Loulan Kingdom", "Loulan"], "miran": ["Miran (Xinjiang)", "Miran fort"],
    "charklik": ["Ruoqiang Town", "Charklik"], "cherchen": ["Qiemo Town", "Cherchen"], "niya": ["Niya (Tarim Basin)", "Niya ruins", "Niya site", "Cadota"],
    "keriya": ["Keriya Town", "Keriya"], "khotan": ["Hotan"], "yarkand": ["Shache Town", "Yarkant County"],
    "bedel": ["Bedel Pass"], "karakol": ["Karakol"], "suyab": ["Suyab"], "taraz": ["Taraz"],
    "isfijab": ["Sayram (town)", "Sayram, Kazakhstan", "Isfijab"], "tashkent": ["Tashkent"], "torugart": ["Torugart Pass"],
    "tashrabat": ["Tash Rabat"], "naryn": ["Naryn"], "irkeshtam": ["Irkeshtam Pass", "Irkeshtam"], "osh": ["Osh"],
    "andijan": ["Andijan"], "khujand": ["Khujand"], "tashkurgan": ["Tashkurgan Town", "Tashkurgan"],
    "khunjerab": ["Khunjerab Pass"], "hunza": ["Karimabad, Hunza", "Karimabad"], "gilgit": ["Gilgit"],
    "wakhjir": ["Wakhjir Pass"], "ishkashim": ["Ishkashim", "Eshkashem"], "faizabad": ["Fayzabad, Badakhshan"],
    "kunduz": ["Kunduz"], "balkh": ["Balkh"], "termez": ["Termez"], "bamiyan": ["Bamyan"], "kabul": ["Kabul"],
    "khyber": ["Khyber Pass"], "peshawar": ["Peshawar"], "taxila": ["Taxila"], "herat": ["Herat"],
    "kandahar": ["Kandahar"], "ghazni": ["Ghazni"], "multan": ["Multan"], "samarkand": ["Samarkand"],
    "bukhara": ["Bukhara"], "merv": ["Merv"], "tus": ["Tus, Iran"], "nishapur": ["Nishapur"], "rayy": ["Ray, Iran", "Rey, Iran"],
    "sultaniyeh": ["Soltaniyeh"], "tabriz": ["Tabriz"], "maragheh": ["Maragheh"], "hamadan": ["Hamadan"],
    "bisotun": ["Behistun Inscription"], "kermanshah": ["Kermanshah"], "baghdad": ["Baghdad"], "ctesiphon": ["Ctesiphon"],
    "babylon": ["Babylon"], "susa": ["Susa"], "basra": ["Basra"], "isfahan": ["Isfahan"], "yazd": ["Yazd"],
    "kerman": ["Kerman"], "persepolis": ["Persepolis"], "shiraz": ["Shiraz"], "siraf": ["Siraf"],
    "hormuz": ["Hormuz Island"], "erzurum": ["Erzurum"], "trebizond": ["Trabzon"], "raqqa": ["Raqqa"],
    "dura": ["Dura-Europos"], "palmyra": ["Palmyra"], "aleppo": ["Aleppo"], "antioch": ["Antioch"],
    "damascus": ["Damascus"], "tyre": ["Tyre, Lebanon"], "acre": ["Acre, Israel"], "petra": ["Petra"],
    "gaza": ["Gaza City"], "pelusium": ["Pelusium"], "alexandria": ["Alexandria"], "tarsus": ["Tarsus, Mersin"],
    "ayas": ["Yumurtalık"], "cilicia": ["Cilician Gates"], "sultanhan": ["Sultan Han"], "cappadocia": ["Göreme"],
    "konya": ["Konya"], "nicaea": ["İznik"], "constantinople": ["Hagia Sophia"], "hanzhong": ["Hanzhong"],
    "guangyuan": ["Guangyuan"], "jianmen": ["Jianmen Pass"], "mianyang": ["Mianyang"], "chengdu": ["Chengdu"],
    "dujiangyan": ["Dujiangyan"], "leshan": ["Leshan Giant Buddha"], "yaan": ["Ya'an"], "luding": ["Luding Bridge"],
    "kangding": ["Kangding"], "litang": ["Litang Town", "Litang County"], "batang": ["Batang Town", "Batang County"],
    "chamdo": ["Chamdo"], "lhorong": ["Zito, Tibet", "Zito Town", "Lhorong County"], "lhari": ["Lhari Town", "Lhari, Tibet", "Lhari County"], "lhasa": ["Lhasa"],
    "shigatse": ["Shigatse"], "lhatse": ["Lhatse Town", "Quxar", "Lhatse"], "tingri": ["Tingri (village)", "Tingri, Tibet", "Gangar, Tibet", "Tingri Town", "Tingri"],
    "kyirong": ["Gyirong Town", "Kyirong"], "kathmandu": ["Kathmandu"], "lumbini": ["Lumbini"],
    "kushinagar": ["Kushinagar"], "vaishali": ["Vaishali (ancient city)"], "pataliputra": ["Pataliputra"],
    "nalanda": ["Nalanda mahavihara", "Nalanda"], "rajgir": ["Rajgir"], "bodhgaya": ["Bodh Gaya"],
    "tamralipti": ["Tamluk"], "varanasi": ["Varanasi"], "prayag": ["Triveni Sangam", "Prayagraj"],
    "kaushambi": ["Kosambi", "Kaushambi"], "kannauj": ["Kannauj"], "mathura": ["Mathura"], "delhi": ["Delhi"],
    "thanesar": ["Thanesar"], "jalandhar": ["Jalandhar"], "lahore": ["Lahore"], "barbarikon": ["Banbhore", "Barbarikon"],
    "hellespont": ["Dardanelles"], "granicus": ["Battle of the Granicus"], "gordion": ["Gordion"],
    "issus": ["Battle of Issus"], "gaugamela": ["Battle of Gaugamela"],
}
API = "https://en.wikipedia.org/w/api.php"


def lookup(titles):
    """Coordinates of each article (following redirects), by the title asked for."""
    q = urllib.parse.urlencode({"action": "query", "titles": "|".join(titles),
                                "redirects": 1, "format": "json", "coprimary": "all", "colimit": "max",
                                "prop": "coordinates|description"})
    req = urllib.request.Request(f"{API}?{q}", headers={"User-Agent": "silk-road-map-build/1.0"})
    for wait in (5, 15, 45, 0):
        try:
            data = json.load(urllib.request.urlopen(req))["query"]
            break
        except urllib.error.HTTPError as e:
            if e.code != 429 or not wait:
                raise
            time.sleep(wait)
    alias = {t: t for t in titles}
    for key in ("normalized", "redirects"):
        for r in data.get(key, []):
            for t, v in alias.items():
                if v == r["from"]:
                    alias[t] = r["to"]
    def best(cs):
        c = next((c for c in cs if "primary" in c), cs[0])
        return c["lat"], c["lon"]

    found = {p["title"]: best(p["coordinates"]) for p in data["pages"].values() if p.get("coordinates")}
    about = {p["title"]: p.get("description", "") for p in data["pages"].values()}
    return {t: (alias[t], found[alias[t]], about.get(alias[t], "")) for t in titles if alias[t] in found}


def km(a, b):
    p1, p2 = math.radians(a[0]), math.radians(b[0])
    d = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(math.radians(b[1] - a[1]) / 2) ** 2
    return 12742 * math.asin(math.sqrt(d))


def main():
    every = sorted({t for ts in TITLES.values() for t in ts})
    found = {}
    for i in range(0, len(every), 40):
        found.update(lookup(every[i:i + 40]))
        time.sleep(2)
    out = {}
    for pid, (name, lat, lon, kind) in PLACES.items():
        hit = next(((t, found[t]) for t in TITLES.get(pid, []) if t in found), None)
        if hit:
            article, (la, lo), about = hit[1]
            out[pid] = {"lat": round(la, 4), "lon": round(lo, 4), "source": f"Wikipedia: {article}", "about": about}
            off = km((lat, lon), (la, lo))
            if off > 15:
                print(f"  {pid:14s} moved {off:6.0f} km  ({lat}, {lon}) -> ({la:.3f}, {lo:.3f})  [{article}]")
        else:
            out[pid] = {"lat": lat, "lon": lon, "source": "places.py"}
            if pid in TITLES:
                print(f"  {pid:14s} NOT FOUND, kept ({lat}, {lon})")
    (GEO / "places.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
    print(len([v for v in out.values() if v["source"] != "places.py"]), "of", len(out), "from Wikipedia")


if __name__ == "__main__":
    main()
