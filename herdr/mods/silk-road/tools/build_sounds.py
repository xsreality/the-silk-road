#!/usr/bin/env python3
"""Builds sounds/: the cues, the ambience of the road and a little music, made from noise, decaying partials, plucked
strings and filters. The standard library makes each sound; lame turns it into an MP3 at each volume a setting offers.
The same input always gives the same files. Names after the script build only those."""
import math
import os
import shutil
import subprocess
import sys
import tempfile
import wave
from bisect import bisect
from random import Random

SR = 32000
TAU = 2 * math.pi
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "sounds")


def n(sec):
    return int(round(sec * SR))


def noise(sec, rng):
    return [rng.uniform(-1, 1) for _ in range(n(sec))]


def shape(x, fn):
    return [v * fn(i / SR) for i, v in enumerate(x)]


def norm(x, peak=1.0):
    top = max((abs(v) for v in x), default=0)
    return [v * peak / top for v in x] if top else x


def mix(dst, x, at=0.0, gain=1.0):
    i0 = n(at)
    if i0 + len(x) > len(dst):
        dst.extend([0.0] * (i0 + len(x) - len(dst)))
    for i, v in enumerate(x):
        dst[i0 + i] += v * gain
    return dst


def hit(attack, decay):
    return lambda t: t / attack if t < attack else math.exp(-(t - attack) / decay)


def fades(sec, fin, fout):
    return lambda t: max(0.0, min(1.0, t / fin if fin else 1.0, (sec - t) / fout if fout else 1.0))


def biquad(x, kind, f, q=0.707):
    """An RBJ filter: "lp", "hp" or "bp" (0 dB at the peak). f may be a function of time, for a sweep."""
    sweep = callable(f)

    def coef(fc):
        fc = min(max(fc, 20.0), SR * 0.45)
        w = TAU * fc / SR
        c, al = math.cos(w), math.sin(w) / (2 * q)
        if kind == "lp":
            b0, b1, b2 = (1 - c) / 2, 1 - c, (1 - c) / 2
        elif kind == "hp":
            b0, b1, b2 = (1 + c) / 2, -(1 + c), (1 + c) / 2
        else:
            b0, b1, b2 = al, 0.0, -al
        a0 = 1 + al
        return b0 / a0, b1 / a0, b2 / a0, -2 * c / a0, (1 - al) / a0

    b0, b1, b2, a1, a2 = coef(f(0) if sweep else f)
    out, x1, x2, y1, y2 = [0.0] * len(x), 0.0, 0.0, 0.0, 0.0
    for i, v in enumerate(x):
        if sweep and i % 32 == 0:
            b0, b1, b2, a1, a2 = coef(f(i / SR))
        y = b0 * v + b1 * x1 + b2 * x2 - a1 * y1 - a2 * y2
        x2, x1, y2, y1 = x1, v, y1, y
        out[i] = y
    return out


def modes(parts, sec):
    """Struck things ring as a few partials, each (frequency, amplitude, seconds to fall by e)."""
    out = [0.0] * n(sec)
    for f, a, d in parts:
        if f >= SR * 0.45 or a <= 0:
            continue
        w, r = TAU * f / SR, math.exp(-1 / (d * SR))
        c, s = math.cos(w), math.sin(w)
        re, im = 0.0, a
        last = min(len(out), int(d * SR * math.log(a / 1e-5)) + 1)
        for i in range(last):
            out[i] += re * min(1.0, i / 16)
            re, im = (re * c - im * s) * r, (re * s + im * c) * r
    return out


def drift(rng, rate, k=4):
    """A smooth wandering value about 0, within -1..1."""
    waves = [(rate * rng.uniform(0.5, 1.6), rng.uniform(0, TAU)) for _ in range(k)]
    return lambda t: sum(math.sin(TAU * f * t + p) for f, p in waves) / k


def reverb(x, wet=0.2, size=1.0, tail=1.0):
    """Schroeder's reverb: four damped combs and two all-passes, for the walls of a town or a wide valley."""
    x = x + [0.0] * n(tail)
    combs = [int(d * size * SR) for d in (0.0297, 0.0371, 0.0411, 0.0437)]
    fb = min(0.86, 0.7 + 0.06 * size)
    y = [0.0] * len(x)
    for d in combs:
        buf, low, j = [0.0] * d, 0.0, 0
        for i, v in enumerate(x):
            out = buf[j]
            low = out * 0.6 + low * 0.4
            buf[j] = v + low * fb
            j = (j + 1) % d
            y[i] += out / 4
    for d, g in ((int(0.005 * SR), 0.7), (int(0.0017 * SR), 0.7)):
        buf, j = [0.0] * d, 0
        for i, v in enumerate(y):
            b = buf[j]
            buf[j] = v + b * g
            y[i] = b - v * g
            j = (j + 1) % d
    return [a + wet * b for a, b in zip(x, y)]


# ---------- the parts sounds are made of ----------

# A camel bell of hammered copper with an iron clapper: a clank of inharmonic partials, each pair a little out of tune.
CAMEL_BELL = [(1.0, 1.0, 0.9), (1.006, 0.55, 0.8), (2.41, 0.5, 0.5), (2.47, 0.35, 0.45), (3.93, 0.35, 0.28),
              (5.38, 0.22, 0.18), (7.02, 0.14, 0.1), (9.1, 0.08, 0.07)]


def bell(f0, rng, ring=1.0):
    body = modes([(f0 * r * (1 + rng.uniform(-0.004, 0.004)), a, d * ring) for r, a, d in CAMEL_BELL], 2.6 * ring)
    click = biquad(shape(noise(0.008, rng), lambda t: 1 - t / 0.008), "bp", 3600, 1.2)
    out = mix(norm(body), norm(click), 0, 0.35)
    if rng.random() < 0.5:
        mix(out, norm(modes([(f0 * r, a, d * 0.4) for r, a, d in CAMEL_BELL[:4]], 0.8)), rng.uniform(0.03, 0.06), 0.3)
    return out


def swaying(f0, sec, rng, every=0.6, start=0.0):
    """A bell swinging on a walking camel: a strike each stride, never quite the same."""
    out, t = [0.0] * n(sec), start
    while t < sec - 0.3:
        mix(out, bell(f0, rng), t, rng.uniform(0.45, 1.0))
        t += every * rng.uniform(0.85, 1.2)
    return out


def pads(sec, rng, stride=0.62, level=1.0):
    """Soft camel feet in sand: each side's two feet land close together, a muffled thud and a crunch."""
    out, t = [0.0] * n(sec), rng.uniform(0, 0.15)
    while t < sec - 0.15:
        for lag in (0.0, rng.uniform(0.07, 0.11)):
            thud = norm(shape(biquad(noise(0.12, rng), "lp", 150, 0.9), hit(0.01, 0.03)))
            crunch = norm(shape(biquad(noise(0.06, rng), "hp", 2500), hit(0.002, 0.012)))
            mix(out, thud, t + lag, rng.uniform(0.6, 1.0) * level)
            mix(out, crunch, t + lag + 0.006, rng.uniform(0.08, 0.16) * level)
        t += stride / 2 * rng.uniform(0.9, 1.1)
    return out


def wood(f0, rng, decay=1.0):
    body = modes([(f0, 1.0, 0.05 * decay), (f0 * 2.8, 0.6, 0.03 * decay), (f0 * 6.1, 0.35, 0.015 * decay), (f0 * 9.3, 0.2, 0.01 * decay)], 0.4)
    click = biquad(shape(noise(0.01, rng), hit(0.0005, 0.002)), "hp", 1500)
    return mix(norm(body), norm(click), 0, 0.4)


def crackles(sec, rng, rate, level=1.0, low=1500, high=5000):
    """Fire, splinters or sand: many tiny clicks at random, a few of them loud."""
    out, t = [0.0] * n(sec), 0.0
    while True:
        t += rng.expovariate(rate)
        if t >= sec - 0.02:
            return out
        click = biquad(shape(noise(0.012, rng), hit(0.0003, rng.uniform(0.0008, 0.003))), "bp", rng.uniform(low, high), 1.5)
        mix(out, norm(click), t, level * rng.random() ** 3)


def gust(sec, rng, centre, spread, q, hiss, whistle, calm=0.0):
    """Wind: noise in a band that wanders as the gusts rise and fall, a whistle, and blown sand or snow."""
    g = drift(rng, 0.35)
    swell = lambda t: max(0.15, min(1.0, 0.6 + 0.4 * g(t))) * (1 - calm) + calm * 0.5
    body = norm(shape(biquad(noise(sec, rng), "bp", lambda t: centre + spread * swell(t), q), swell))
    howl = norm(shape(biquad(noise(sec, rng), "bp", lambda t: centre * 2 + spread * 1.6 * swell(t), 14), lambda t: swell(t) ** 2))
    sand = norm(shape(biquad(noise(sec, rng), "hp", 3000), lambda t: swell(t) ** 1.5 * (0.7 + 0.3 * rng.random())))
    out = mix(list(body), howl, 0, whistle)
    return mix(out, sand, 0, hiss)


def tone(sec, f, rng, harm=(1.0, 0.12, 0.04), attack=0.04, release=0.08, breath=0.02):
    """A soft whistled or hooted note; f is a function of time."""
    out, ph = [0.0] * n(sec), 0.0
    for i in range(len(out)):
        t = i / SR
        ph += TAU * f(t) / SR
        out[i] = sum(a * math.sin((k + 1) * ph) for k, a in enumerate(harm)) * min(1.0, t / attack, (sec - t) / release)
    air = shape(biquad(noise(sec, rng), "bp", f(0) * 2, 2), lambda t: min(1.0, t / attack, (sec - t) / release))
    return mix(norm(out), norm(air), 0, breath)


def jingles(rng, count=7, level=1.0):
    """The rings inside a frame drum's rim, shaken by each stroke."""
    out = [0.0] * n(0.3)
    for _ in range(count):
        f = rng.uniform(4200, 9000)
        ring = modes([(f, 1, rng.uniform(0.04, 0.12)), (f * 1.53, 0.5, 0.05)], 0.25)
        mix(out, ring, rng.uniform(0, 0.03), rng.uniform(0.3, 1) * level)
    return out


def coin(rng):
    k = rng.uniform(0.9, 1.15)
    return modes([(2900 * k, 1, 0.16), (4730 * k, 0.7, 0.11), (6810 * k, 0.5, 0.07), (8330 * k, 0.3, 0.05)], 0.3)


def voice(sec, rng):
    """One distant speaker: a buzz through two vowel formants that change syllable by syllable."""
    vowels = [(730, 1090), (270, 2290), (300, 870), (530, 1840), (570, 840), (440, 1020), (660, 1720), (390, 1990)]
    starts, f1s, f2s, amps, t = [], [], [], [], 0.0
    while t < sec:
        v = rng.choice(vowels)
        starts.append(t)
        f1s.append(v[0])
        f2s.append(v[1])
        amps.append(0.0 if rng.random() < 0.22 else rng.uniform(0.4, 1.0))
        t += rng.uniform(0.09, 0.24)
    seg = lambda t: max(0, bisect(starts, t) - 1)
    pitch, buzz, ph = rng.uniform(95, 230), [0.0] * n(sec), 0.0
    wander = drift(rng, 0.8)
    for i in range(len(buzz)):
        ph += pitch * (1 + 0.12 * wander(i / SR)) / SR
        if ph >= 1:
            ph -= 1
            buzz[i] = 1.0
    say = lambda t: amps[seg(t)]
    sm = [0.0] * len(buzz)
    level = 0.0
    for i in range(len(buzz)):
        level += (say(i / SR) - level) * 0.004
        sm[i] = level
    a = biquad(buzz, "bp", lambda t: f1s[seg(t)], 6)
    b = biquad(buzz, "bp", lambda t: f2s[seg(t)], 8)
    return [(x + 0.6 * y) * s for x, y, s in zip(a, b, sm)]


def brass(sec, f, rng, swell):
    """A long trumpet: its harmonics grow brighter as it gets louder, with a lip glide at the start."""
    out, ph = [0.0] * n(sec), 0.0
    vib = drift(rng, 5, 1)
    for i in range(len(out)):
        t = i / SR
        e = swell(t)
        fi = f * (1 - 0.03 * math.exp(-t / 0.05)) * (1 + 0.004 * vib(t) * min(1, t / 0.5))
        ph += TAU * fi / SR
        p = 2.4 - 1.3 * e
        out[i] = e * sum(math.sin(k * ph) / k ** p for k in range(1, 22) if f * k < SR * 0.4)
    air = shape(biquad(noise(sec, rng), "bp", 1400, 1.2), swell)
    return mix(norm(out), norm(air), 0, 0.03)


def membrane(f_hi, f_lo, rng, decay=0.3):
    """A frame drum's skin: the pitch drops as the skin settles, with a few inharmonic overtones."""
    sec = decay * 4
    out, ph = [0.0] * n(sec), 0.0
    for i in range(len(out)):
        t = i / SR
        ph += TAU * (f_lo + (f_hi - f_lo) * math.exp(-t / 0.03)) / SR
        out[i] = math.sin(ph) * hit(0.002, decay)(t)
    over = modes([(f_lo * 1.59, 0.4, decay * 0.6), (f_lo * 2.14, 0.3, decay * 0.4), (f_lo * 2.65, 0.2, decay * 0.3)], sec)
    slap = biquad(shape(noise(0.03, rng), hit(0.001, 0.006)), "bp", 900, 1)
    return mix(mix(norm(out), norm(over), 0, 0.5), norm(slap), 0, 0.3)


# ---------- the sounds ----------

def s_bell(rng):
    """Breaking camp: one camel walks on, its bell swinging."""
    out = swaying(430, 3.0, rng, 0.62)
    return mix(out, pads(3.0, rng), 0, 0.25)


def s_setout(rng):
    """A new caravan sets out from Chang'an: the lead bell, then two camels on the move."""
    out = norm(bell(300, rng, ring=1.4))
    mix(out, swaying(440, 3.6, rng, 0.6, 0.45), 0, 0.8)
    mix(out, swaying(620, 3.6, rng, 0.55, 0.7), 0, 0.55)
    return mix(out, pads(3.6, rng), 0, 0.3)


def s_camp(rng):
    """Making camp: the tent cloth thrown out, two pegs knocked in, and a fire catching."""
    out = [0.0] * n(3.4)
    cloth = norm(shape(biquad(noise(0.45, rng), "bp", 650, 0.8), lambda t: abs(math.sin(TAU * 11 * t)) * hit(0.03, 0.12)(t)))
    mix(out, cloth, 0, 0.55)
    mix(out, wood(230, rng), 0.5, 0.8)
    mix(out, wood(215, rng), 0.88, 0.7)
    fire = fades(2.2, 0.6, 0.4)
    rumble = norm(shape(biquad(noise(2.2, rng), "lp", 280), lambda t: fire(t) * (0.75 + 0.25 * math.sin(TAU * 0.7 * t))))
    mix(out, rumble, 1.15, 0.22)
    mix(out, shape(crackles(2.2, rng, 28), fire), 1.15, 0.7)
    for at in (1.6, 2.3, 2.75):
        mix(out, norm(biquad(shape(noise(0.03, rng), hit(0.0005, 0.006)), "bp", rng.uniform(800, 1500), 1.4)), at, 0.6)
    return out


def s_crack(rng):
    """A cart wheel gives way: the spokes creak, snap, and the pieces fall."""
    out = [0.0] * n(2.0)
    creak, t, gap = [0.0] * n(0.6), 0.0, 0.013
    while t < 0.58:
        creak[n(t)] = 0.3 + t
        t += gap
        gap = max(0.005, gap * 0.985)
    creak = mix(biquad(creak, "bp", 520, 9), biquad(creak, "bp", 1150, 7), 0, 0.7)
    mix(out, norm(creak), 0, 0.45)
    snap = norm(biquad(shape(noise(0.05, rng), hit(0.0005, 0.012)), "hp", 300))
    mix(out, snap, 0.6, 1.0)
    mix(out, norm(modes([(180, 1, 0.12), (420, 0.8, 0.08), (890, 0.6, 0.05), (1700, 0.4, 0.03)], 0.5)), 0.6, 0.7)
    mix(out, crackles(0.08, rng, 220, 1, 1500, 6000), 0.6, 0.6)
    mix(out, norm(shape([math.sin(TAU * 70 * i / SR) for i in range(n(0.4))], hit(0.005, 0.12))), 0.64, 0.55)
    for i, at in enumerate((0.75, 0.92, 1.05, 1.14, 1.2)):
        mix(out, wood(rng.uniform(600, 1300), rng, 0.6), at, 0.5 * 0.75 ** i)
    return reverb(out, 0.12, 0.8, 0.4)


def s_vultures(rng):
    """Vultures come down: heavy wingbeats, a landing, and the hiss they make instead of a call."""
    out = [0.0] * n(3.0)
    for i, at in enumerate((0.1, 0.42, 0.75, 1.02)):
        flap = norm(shape(biquad(noise(0.3, rng), "bp", lambda t: 250 + 1600 * t, 1.1), hit(0.07, 0.07)))
        mix(out, flap, at, 0.6 + 0.12 * i)
    mix(out, norm(shape(biquad(noise(0.12, rng), "lp", 200), hit(0.005, 0.03))), 1.2, 0.5)
    for at, length, level in ((1.55, 0.7, 0.55), (2.35, 0.45, 0.35)):
        rough = drift(rng, 35, 3)
        hiss = norm(shape(biquad(noise(length, rng), "bp", 2800, 1.2), lambda t: (0.6 + 0.4 * rough(t)) * fades(length, 0.06, 0.2)(t)))
        mix(out, hiss, at, level)
    return reverb(out, 0.15, 1.2, 0.5)


def s_storm(rng, snow):
    """A sandstorm or a snowstorm closes in: a long rising gust."""
    sec = 5.0
    w = gust(sec, rng, 420 if snow else 340, 380 if snow else 300, 1.6, 0.12 if snow else 0.4, 0.45 if snow else 0.22)
    if not snow:
        mix(w, crackles(sec, rng, 260, 1, 2500, 7000), 0, 0.12)
    return shape(w, fades(sec, 1.4, 1.4))


def s_horn(rng):
    """A traveller of history rides in: the long trumpet, the karnay, played at a town gate."""
    out = [0.0] * n(3.0)
    mix(out, brass(0.75, 116, rng, fades(0.75, 0.12, 0.15)), 0, 0.7)
    mix(out, brass(2.1, 174, rng, lambda t: min(1.0, t / 0.35, (2.1 - t) / 0.5) * (0.75 + 0.25 * min(1, t / 1.2))), 0.85, 1.0)
    return reverb(out, 0.35, 1.6, 1.4)


def s_drums(rng):
    """A festival: a doira frame drum, the deep dum in the middle and the bright tek at the rim, its rings shaking."""
    out, beat = [0.0] * n(3.4), 0.19
    pattern = "D.ttD.t.Dt.tD.rr"
    for i, k in enumerate(pattern * 1):
        at = i * beat
        if k == "D":
            mix(out, membrane(120, 88, rng, 0.3), at, 1.0)
            mix(out, jingles(rng, 5, 0.4), at, 0.25)
        elif k in "tr":
            for j in range(1 if k == "t" else 2):
                tek = mix(norm(modes([(430, 1, 0.05), (690, 0.7, 0.04), (1120, 0.5, 0.03)], 0.2)),
                          norm(biquad(shape(noise(0.02, rng), hit(0.0005, 0.004)), "bp", 3200, 1.2)), 0, 0.5)
                mix(out, tek, at + j * beat / 2, rng.uniform(0.45, 0.6))
                mix(out, jingles(rng, 8), at + j * beat / 2, 0.35)
    mix(out, membrane(120, 85, rng, 0.45), len(pattern) * beat, 1.0)
    return reverb(out, 0.18, 1.0, 0.8)


def s_trade(rng):
    """Two caravans trade: each bell answers the other, then the coins are counted into a palm."""
    out = [0.0] * n(3.0)
    mix(out, norm(bell(430, rng)), 0, 0.7)
    mix(out, norm(bell(590, rng)), 0.38, 0.55)
    t = 1.0
    for _ in range(6):
        mix(out, norm(coin(rng)), t, rng.uniform(0.35, 0.55))
        if rng.random() < 0.4:
            mix(out, norm(coin(rng)), t + rng.uniform(0.02, 0.04), 0.2)
        t += rng.uniform(0.11, 0.2)
    for _ in range(9):
        mix(out, norm(coin(rng)), t + 0.15 + rng.uniform(0, 0.16), rng.uniform(0.1, 0.25))
    return out


def s_arrive(rng):
    """The far end of the road: a great bronze bell, struck with a swinging log."""
    sec = 5.5
    hum = modes([(98, 1, 5), (98.6, 0.7, 5), (263, 0.6, 2.6), (266, 0.45, 2.4), (510, 0.3, 1.2), (845, 0.18, 0.6), (1270, 0.1, 0.35)], sec)
    thump = norm(biquad(shape(noise(0.1, rng), hit(0.002, 0.02)), "lp", 400))
    return shape(mix(norm(hum), thump, 0, 0.3), fades(sec, 0, 1.2))


# ---------- ambience: a few seconds of the place a caravan is in ----------

def a_wind(rng):
    sec = 6.0
    w = gust(sec, rng, 300, 220, 1.2, 0.25, 0.08, calm=0.4)
    return shape(w, fades(sec, 1.2, 1.6))


def a_gale(rng):
    sec = 6.0
    w = gust(sec, rng, 520, 420, 1.8, 0.1, 0.6)
    return shape(w, fades(sec, 1.2, 1.6))


def a_river(rng):
    sec = 6.0
    flow = norm(shape(biquad(noise(sec, rng), "lp", 900), lambda t: 0.8 + 0.2 * math.sin(TAU * 0.3 * t)))
    out, t = list(flow), 0.0
    out = [v * 0.35 for v in out]
    while t < sec - 0.2:
        t += rng.expovariate(45)
        f0, tau = math.exp(rng.uniform(math.log(350), math.log(2400))), rng.uniform(0.008, 0.03)
        b, ph = [0.0] * n(tau * 5), 0.0
        for i in range(len(b)):
            u = i / SR
            ph += TAU * f0 * (1 + 0.5 * u / (tau * 5)) / SR
            b[i] = math.sin(ph) * hit(0.001, tau)(u)
        mix(out, b, t, rng.random() ** 2 * 0.5)
    return shape(out[:n(sec)], fades(sec, 1.2, 1.6))


def a_town(rng):
    """Outside a caravanserai: the coppersmiths' street, a crowd at the market, a bell passing."""
    sec = 6.0
    crowd = [0.0] * n(sec)
    for _ in range(8):
        mix(crowd, norm(voice(sec, rng)), 0, rng.uniform(0.3, 1.0))
    out = [v * 0.5 for v in norm(biquad(crowd, "lp", 2200))]
    for f0, every, level in ((1180, 0.36, 0.3), (1460, 0.5, 0.18)):
        t = rng.uniform(0, 0.3)
        while t < sec - 0.5:
            k = rng.uniform(0.97, 1.03)
            tap = modes([(f0 * k, 1, 0.35), (f0 * 2.03 * k, 0.7, 0.25), (f0 * 3.15 * k, 0.5, 0.15), (f0 * 4.3 * k, 0.35, 0.1), (f0 * 5.6 * k, 0.2, 0.07)], 0.6)
            mix(out, norm(tap), t, level * rng.uniform(0.6, 1))
            t += every * rng.choice((1, 1, 0.5, 2))
    mix(out, swaying(520, 3.0, rng, 0.65), 2.2, 0.18)
    return shape(reverb(out, 0.25, 1.4, 0.8), fades(sec + 0.8, 1.0, 1.8))


def a_crickets(rng):
    sec = 6.0
    out = [0.0] * n(sec)
    for f, every, level in ((4600, 0.55, 1.0), (4350, 0.68, 0.6), (4850, 0.5, 0.4), (4100, 0.8, 0.3)):
        t = rng.uniform(0, every)
        while t < sec - 0.2:
            for p in range(rng.choice((3, 3, 4))):
                start, length = t + p * 0.034, 0.02
                pulse = [math.sin(TAU * f * (i / SR)) * math.sin(math.pi * i / n(length)) ** 2 for i in range(n(length))]
                mix(out, pulse, start, level)
            t += every * rng.uniform(0.95, 1.06)
    mix(out, a_wind(rng), 0, 0.15)
    return shape(out[:n(sec)], fades(sec, 1.0, 1.4))


def a_owl(rng):
    """An eagle-owl in the dark: a deep 'oo-hu', twice."""
    sec = 6.0
    out = [0.0] * n(sec)
    for at in (0.8, 3.9):
        mix(out, tone(0.2, lambda t: 330 - 60 * t, rng, (1.0, 0.15, 0.05)), at, 1.0)
        mix(out, tone(0.34, lambda t: 305 - 70 * t, rng, (1.0, 0.12, 0.04)), at + 0.27, 0.8)
    out = reverb(out, 0.3, 2.0, 0.6)
    mix(out, a_wind(rng), 0, 0.12)
    return shape(out, fades(len(out) / SR, 0.5, 1.2))


def a_cuckoo(rng):
    sec = 6.0
    out = [0.0] * n(sec)
    for i in range(4):
        at = 0.6 + i * 0.85
        mix(out, tone(0.16, lambda t: 690 - 40 * t, rng, (1.0, 0.08)), at, 1.0 - 0.1 * i)
        mix(out, tone(0.26, lambda t: 565 - 30 * t, rng, (1.0, 0.08)), at + 0.27, 0.9 - 0.1 * i)
    out = reverb(out, 0.35, 2.2, 0.6)
    mix(out, a_wind(rng), 0, 0.2)
    return shape(out, fades(len(out) / SR, 0.6, 1.4))


def a_road(rng):
    """Out on the open road: your own camels walking, their bells further down the line."""
    sec = 6.0
    out = pads(sec, rng, 0.66, 1.0)
    mix(out, swaying(450, sec, rng, 0.66), 0, 0.35)
    mix(out, biquad(swaying(600, sec, rng, 0.6, 0.3), "lp", 2500), 0, 0.18)
    mix(out, a_wind(rng), 0, 0.3)
    return shape(out[:n(sec)], fades(sec, 1.0, 1.6))


# ---------- the road underfoot, the animals and the weather around it ----------

def bed(sec, rng, level):
    """A faint wind under a clip, so it does not start out of silence."""
    return [v * level for v in norm(a_wind(rng))[:n(sec)]]


def thud(rng, f, decay):
    return norm(shape(biquad(noise(0.15, rng), "lp", f, 0.9), hit(0.006, decay)))


def burst(rng, sec, kind, f, q, attack, decay):
    return norm(shape(biquad(noise(sec, rng), kind, f, q), hit(attack, decay)))


def footfall(surface, beast, rng):
    """One foot coming down: a camel's soft pad, a horse's hoof, a walker's sandal, on each kind of ground."""
    out = [0.0] * n(0.3)
    heavy = {"horse": 1.0, "camel": 0.8, "foot": 0.5}[beast]
    if surface == "sand":
        mix(out, thud(rng, 140, 0.03), 0, heavy)
        mix(out, burst(rng, 0.09, "bp", 1300, 0.7, 0.01, 0.035), 0.005, 0.18)
        mix(out, burst(rng, 0.05, "hp", 2600, 0.7, 0.002, 0.01), 0.004, 0.12)
    elif surface == "stone":
        if beast == "horse":
            f0 = rng.uniform(720, 980)
            mix(out, norm(modes([(f0, 1, 0.02), (f0 * 1.72, 0.7, 0.013), (f0 * 2.93, 0.4, 0.008), (f0 * 4.4, 0.2, 0.005)], 0.12)), 0, 0.8)
            mix(out, burst(rng, 0.02, "hp", 2500, 0.7, 0.0005, 0.003), 0, 0.5)
            mix(out, thud(rng, 200, 0.02), 0, 0.5)
        else:
            mix(out, thud(rng, 210 if beast == "camel" else 320, 0.02), 0, heavy)
            if beast == "foot":
                mix(out, burst(rng, 0.04, "bp", 1100, 1.0, 0.001, 0.012), 0, 0.5)
        mix(out, crackles(0.12, rng, 220, 1, 1500, 5000), 0.005, 0.3)
    elif surface == "snow":
        crunch = shape(crackles(0.16, rng, 650, 1, 700, 3200), lambda t: hit(0.025, 0.05)(t))
        mix(out, norm(crunch), 0, 0.55)
        mix(out, thud(rng, 110, 0.03), 0, heavy * 0.6)
    else:
        mix(out, burst(rng, 0.16, "bp", 2100, 0.6, 0.03, 0.05), 0, 0.3)
        mix(out, thud(rng, 130, 0.03), 0.01, heavy * 0.8)
    return out


def steps(surface, beast):
    """Your own party walking on: camels pace in pairs, a horse walks in four, a pilgrim in two with a staff."""
    def make(rng):
        sec = 5.0
        out = [0.0] * n(sec)
        if beast == "camel":
            stride, beats = 0.66, (0.0, 0.08, 0.33, 0.41)
        elif beast == "horse":
            stride, beats = 1.05, (0.0, 0.27, 0.52, 0.79)
        else:
            stride, beats = 1.1, (0.0, 0.55)
        t = rng.uniform(0.05, 0.2)
        while t < sec - 0.3:
            for i, b in enumerate(beats):
                at = t + b * rng.uniform(0.96, 1.04)
                if at < sec - 0.3:
                    mix(out, footfall(surface, beast, rng), at, rng.uniform(0.7, 1.0) * (0.8 if i % 2 else 1.0))
            if beast == "foot" and surface == "stone":
                mix(out, wood(rng.uniform(900, 1100), rng, 0.5), t + 0.3, 0.35)
            if beast == "horse" and rng.random() < 0.5:
                mix(out, jingles(rng, 4), t + rng.uniform(0, stride), 0.12)
            t += stride * rng.uniform(0.97, 1.03)
        mix(out, bed(sec, rng, 0.35 if surface == "snow" else 0.2), 0, 1)
        return shape(out[:n(sec)], fades(sec, 0.6, 1.2))
    return make


def a_bells(rng):
    """Bells down the line of camels, each to its own stride, some near and some far back."""
    sec = 5.5
    out = [0.0] * n(sec)
    for f0, every, level, far in ((410, 0.7, 1.0, False), (560, 0.62, 0.6, False), (330, 0.8, 0.5, True), (720, 0.55, 0.35, True)):
        line = [0.0] * n(sec)
        t = rng.uniform(0, 0.6)
        while t < sec - 1.0:
            if rng.random() < 0.8:
                mix(line, bell(f0, rng, 0.8), t, rng.uniform(0.4, 1.0))
            t += every * rng.uniform(0.8, 1.35)
        mix(out, biquad(line, "lp", 1800) if far else line, 0, level)
    out = reverb(out, 0.12, 1.4, 0.4)[:n(sec)]
    mix(out, bed(sec, rng, 0.15), 0, 1)
    return shape(out[:n(sec)], fades(sec, 0.5, 1.4))


def creak(rng, f, length, gap=0.008):
    """Wood or leather rubbing: a stick-slip pulse train through a few resonances."""
    imp, t = [0.0] * n(length), 0.0
    while t < length:
        imp[min(len(imp) - 1, n(t))] = math.sin(math.pi * t / length)
        t += gap * rng.uniform(0.8, 1.25) * (1 + 0.3 * math.sin(TAU * 3 * t))
    return norm(mix(biquad(imp, "bp", f, 9), biquad(imp, "bp", f * 2.35, 7), 0, 0.6))


def a_creak(rng):
    """The wagon rolls on: its axle groans once a turn, the harness leather creaks, a wheel knocks a stone."""
    sec = 5.5
    out = [0.0] * n(sec)
    t = rng.uniform(0.2, 0.5)
    while t < sec - 0.8:
        mix(out, creak(rng, rng.uniform(360, 480), rng.uniform(0.3, 0.5)), t, rng.uniform(0.5, 0.8))
        t += rng.uniform(1.1, 1.6)
    t = 0.1
    while t < sec - 0.4:
        leather = shape(biquad(noise(0.14, rng), "bp", rng.uniform(600, 900), 3),
                        lambda u: (0.5 + 0.5 * math.sin(TAU * 38 * u)) * math.sin(math.pi * u / 0.14))
        mix(out, norm(leather), t, rng.uniform(0.15, 0.3))
        t += 0.66 * rng.uniform(0.9, 1.1)
    for at in (rng.uniform(1.5, 2.2), rng.uniform(3.3, 4.0)):
        mix(out, wood(rng.uniform(150, 200), rng, 1.4), at, 0.55)
    mix(out, pads(sec, rng, 0.66, 0.4), 0, 1)
    mix(out, bed(sec, rng, 0.15), 0, 1)
    return shape(out[:n(sec)], fades(sec, 0.6, 1.3))


def a_mountain(rng):
    """High on a pass: a thin wind whistling over the rocks, and loose stones trickling down."""
    sec = 6.0
    w = gust(sec, rng, 650, 350, 2.6, 0.06, 0.9, calm=0.25)
    mix(w, crackles(sec, rng, 5, 1, 600, 2500), 0, 0.25)
    return shape(w, fades(sec, 1.2, 1.6))


def river(sec, rng, cutoff, bubbles, splash):
    flow = norm(shape(biquad(noise(sec, rng), "lp", cutoff), lambda t: 0.8 + 0.2 * math.sin(TAU * 0.3 * t)))
    out, t = [v * 0.35 for v in flow], 0.0
    while bubbles and t < sec - 0.2:
        t += rng.expovariate(bubbles)
        f0, tau = math.exp(rng.uniform(math.log(350), math.log(2400))), rng.uniform(0.008, 0.03)
        b, ph = [0.0] * n(tau * 5), 0.0
        for i in range(len(b)):
            u = i / SR
            ph += TAU * f0 * (1 + 0.5 * u / (tau * 5)) / SR
            b[i] = math.sin(ph) * hit(0.001, tau)(u)
        mix(out, b, t, rng.random() ** 2 * 0.5)
    t = 0.0
    while splash and t < sec - 0.5:
        t += rng.expovariate(splash)
        mix(out, burst(rng, 0.3, "bp", rng.uniform(1200, 2600), 0.8, 0.02, 0.08), t, rng.uniform(0.05, 0.15))
    return shape(out[:n(sec)], fades(sec, 1.2, 1.6))


def a_river_far(rng):
    """A river heard before it is seen: a low rush over a wide valley."""
    return river(6.0, rng, 380, 0, 0)


def a_river_near(rng):
    """At the ford: water over stones, bubbling and splashing."""
    return river(6.0, rng, 1600, 80, 3)


def a_market(rng):
    """A bazaar: a crowd, a hawker crying his wares, coins and a hammer at the back."""
    sec = 6.0
    crowd = [0.0] * n(sec)
    for _ in range(10):
        mix(crowd, norm(voice(sec, rng)), 0, rng.uniform(0.3, 1.0))
    out = [v * 0.5 for v in norm(biquad(crowd, "lp", 2400))]
    cry = [0.0] * n(1.4)
    for at, f0, length in ((0.0, 210, 0.45), (0.5, 245, 0.8)):
        note = tone(length, lambda t, f0=f0: f0 * (1 + 0.04 * math.sin(TAU * 5 * t)), rng, (1.0, 0.6, 0.45, 0.3, 0.2, 0.12), 0.05, 0.12, 0.05)
        mix(cry, biquad(biquad(note, "bp", 700, 1.5), "lp", 2500), at, 1.0)
    mix(out, norm(cry), 1.6, 0.35)
    t = 3.4
    for _ in range(5):
        mix(out, norm(coin(rng)), t, rng.uniform(0.15, 0.3))
        t += rng.uniform(0.1, 0.2)
    for i in range(4):
        mix(out, norm(modes([(1250, 1, 0.3), (2540, 0.6, 0.2), (3940, 0.4, 0.1)], 0.5)), 0.4 + i * 1.3, 0.12)
    return shape(reverb(out, 0.22, 1.3, 0.8)[:n(sec)], fades(sec, 1.0, 1.6))


def a_waves(rng):
    """At sea: swells breaking along the hull, their foam hissing away."""
    sec = 6.0
    out = [v * 0.25 for v in norm(shape(biquad(noise(sec, rng), "lp", 220), lambda t: 0.7 + 0.3 * math.sin(TAU * 0.25 * t)))]
    for at in (rng.uniform(0.1, 0.4), rng.uniform(2.9, 3.2)):
        length = 3.2
        env = lambda t: (t / 1.1) ** 2 if t < 1.1 else math.exp(-(t - 1.1) / 0.7)
        body = norm(shape(biquad(noise(length, rng), "lp", lambda t: 300 + 1400 * env(t), 0.7), env))
        foam = norm(shape(biquad(noise(length, rng), "hp", 2500), lambda t: env(max(0.0, t - 0.25)) ** 1.5))
        mix(out, body, at, 0.8)
        mix(out, foam, at, 0.3)
    return shape(out[:n(sec)], fades(sec, 1.0, 1.4))


def a_sails(rng):
    """Under sail: the canvas luffs and fills, the hull creaks and water runs along it."""
    sec = 6.0
    water = norm(shape(biquad(noise(sec, rng), "lp", 700), lambda t: 0.6 + 0.4 * math.sin(TAU * 0.33 * t)))
    out = [v * 0.4 for v in water]
    for at, length in ((rng.uniform(0.3, 0.8), 1.3), (rng.uniform(3.0, 3.6), 1.0)):
        flutter = drift(rng, 1.5)
        rate = lambda t: 11 + 3 * flutter(t)
        ph, env = [0.0], []
        for i in range(n(length)):
            t = i / SR
            ph[0] += rate(t) / SR
            env.append((0.5 + 0.5 * math.sin(TAU * ph[0])) ** 3 * math.sin(math.pi * t / length))
        flap = norm([v * e for v, e in zip(biquad(noise(length, rng), "bp", 380, 0.9), env)])
        mix(out, flap, at, 0.55)
    for at in (rng.uniform(1.8, 2.4), rng.uniform(4.2, 4.7)):
        mix(out, creak(rng, rng.uniform(220, 300), 0.45, 0.012), at, 0.35)
    mix(out, wood(rng.uniform(800, 1000), rng, 0.5), 2.7, 0.15)
    return shape(out[:n(sec)], fades(sec, 1.0, 1.5))


def a_campfire(rng):
    """The fire at camp: a low roar, crackling, a knot that pops and some sap hissing."""
    sec = 6.0
    roar = norm(shape(biquad(noise(sec, rng), "lp", 260), lambda t: 0.75 + 0.25 * drift(rng, 0.8)(t)))
    out = [v * 0.3 for v in roar]
    mix(out, crackles(sec, rng, 24), 0, 0.7)
    for _ in range(3):
        mix(out, norm(biquad(shape(noise(0.03, rng), hit(0.0005, 0.006)), "bp", rng.uniform(700, 1400), 1.4)), rng.uniform(0.5, 5.0), 0.6)
    mix(out, burst(rng, 0.6, "bp", 3200, 2, 0.15, 0.2), rng.uniform(2, 4), 0.06)
    mix(out, bed(sec, rng, 0.12), 0, 1)
    return shape(out[:n(sec)], fades(sec, 1.0, 1.5))


def call(sec, pitch, rng, formants, rough=0.0, trill=(0, 0), harm=14):
    """An animal's voice: a buzzy tone that follows `pitch`, shaped by its throat."""
    out, ph = [0.0] * n(sec), 0.0
    jitter = drift(rng, 30, 3)
    for i in range(len(out)):
        t = i / SR
        f = pitch(t) * (1 + trill[1] * math.sin(TAU * trill[0] * t)) * (1 + 0.02 * rough * jitter(t))
        ph += TAU * f / SR
        out[i] = sum(math.sin(k * ph) / k for k in range(1, harm) if f * k < SR * 0.45)
    if rough:
        gurgle = norm(biquad(noise(sec, rng), "lp", 28))
        out = [v * (1 - rough + rough * abs(g)) for v, g in zip(out, gurgle)]
    voiced = [0.0] * len(out)
    for f, q, a in formants:
        mix(voiced, biquad(out, "bp", f, q), 0, a)
    return shape(norm(voiced), fades(sec, 0.06, 0.15))


def a_groan(rng):
    """A camel complains as it is loaded: a long gurgling groan, then a shorter one."""
    sec = 5.0
    out = [0.0] * n(sec)
    mix(out, call(1.6, lambda t: 95 + 25 * math.sin(math.pi * t / 1.6), rng, ((380, 4, 1.0), (900, 5, 0.6), (2100, 6, 0.2)), 0.7), 0.7, 1.0)
    mix(out, call(0.9, lambda t: 110 - 20 * t, rng, ((420, 4, 1.0), (1000, 5, 0.5)), 0.8), 2.8, 0.7)
    out = reverb(out, 0.2, 1.4, 0.3)[:n(sec)]
    mix(out, bed(sec, rng, 0.2), 0, 1)
    return shape(out[:n(sec)], fades(sec, 0.5, 1.2))


def a_whinny(rng):
    """A horse somewhere in the line whinnies, then snorts."""
    sec = 5.0
    out = [0.0] * n(sec)
    contour = lambda t: 620 + 380 * min(1, t / 0.12) - 520 * max(0, t - 0.12) / 1.2
    v = call(1.35, contour, rng, ((850, 3, 1.0), (1700, 4, 0.7), (2700, 5, 0.3)), 0.3, (13, 0.06), 8)
    mix(out, biquad(v, "lp", 3500), 0.8, 1.0)
    for at in (2.5, 2.85):
        mix(out, burst(rng, 0.3, "bp", 650, 0.7, 0.01, 0.08), at, 0.5)
    out = reverb(out, 0.3, 1.8, 0.4)[:n(sec)]
    mix(out, bed(sec, rng, 0.2), 0, 1)
    return shape(out[:n(sec)], fades(sec, 0.5, 1.2))


def a_sheep(rng):
    """A flock grazing by the road: bleats near and far, and the dull bell of the lead ewe."""
    sec = 5.5
    out = [0.0] * n(sec)
    for at, f0, level in ((0.6, 330, 1.0), (1.8, 290, 0.6), (2.6, 370, 0.45), (3.6, 310, 0.8)):
        length = rng.uniform(0.55, 0.8)
        b = call(length, lambda t, f0=f0: f0 * (1 - 0.06 * t), rng, ((700, 4, 1.0), (1150, 5, 0.7), (2600, 6, 0.25)), 0.2, (7.5, 0.04))
        b = [v * (0.6 + 0.4 * math.sin(TAU * 7.5 * i / SR)) for i, v in enumerate(b)]
        mix(out, biquad(b, "lp", 2800 if level > 0.7 else 1800), at, level)
    for at in (1.0, 2.9, 4.2):
        mix(out, norm(modes([(560, 1, 0.25), (1210, 0.6, 0.15), (1890, 0.35, 0.08)], 0.5)), at + rng.uniform(0, 0.2), 0.12)
    out = reverb(out, 0.25, 1.8, 0.4)[:n(sec)]
    mix(out, bed(sec, rng, 0.2), 0, 1)
    return shape(out[:n(sec)], fades(sec, 0.5, 1.2))


def a_birds(rng):
    """Small birds in the trees by the road, and a lark high up, all a little way off."""
    sec = 5.5
    out = [0.0] * n(sec)
    t = rng.uniform(0.3, 0.7)
    while t < sec - 1.0:
        f0, slope = rng.uniform(2800, 4600), rng.choice((-1, 1)) * rng.uniform(4000, 12000)
        for k in range(rng.randint(3, 7)):
            d = rng.uniform(0.035, 0.07)
            chirp = tone(d, lambda u, f0=f0, slope=slope: f0 + slope * u, rng, (1.0, 0.05), 0.004, 0.012, 0.0)
            mix(out, chirp, t + k * rng.uniform(0.08, 0.12), rng.uniform(0.4, 1.0))
        t += rng.uniform(0.9, 1.6)
    lark, t = [0.0] * n(2.0), 0.0
    while t < 1.9:
        f0 = rng.uniform(3400, 5200)
        mix(lark, tone(0.03, lambda u, f0=f0: f0 + 6000 * u, rng, (1.0,), 0.003, 0.01, 0.0), t, rng.uniform(0.4, 0.9))
        t += 1 / 16
    mix(out, lark, rng.uniform(1.2, 2.5), 0.3)
    out = biquad(reverb(out, 0.3, 1.6, 0.4)[:n(sec)], "lp", 6500)
    mix(out, bed(sec, rng, 0.12), 0, 1)
    return shape(out[:n(sec)], fades(sec, 0.6, 1.3))


# ---------- music: a short phrase now and then, in the mode of the land ----------

def pluck(f, sec, rng, decay=1.2, bright=0.6):
    """A plucked string, Karplus-Strong: a burst of noise rings round a delay line tuned to the note."""
    period = SR / f + 0.5
    d = int(period)
    c = (1 - (period - d)) / (1 + (period - d))
    buf, last = [], 0.0
    for _ in range(d):
        last = bright * rng.uniform(-1, 1) + (1 - bright) * last
        buf.append(last)
    g = math.exp(-1 / (decay * f))
    out, j, x1, y1 = [0.0] * n(sec), 0, 0.0, 0.0
    for i in range(len(out)):
        y = buf[j]
        avg = 0.5 * (y + buf[(j + 1) % d]) * g
        ap = c * avg + x1 - c * y1
        x1, y1 = avg, ap
        buf[j] = ap
        out[i] = y
        j = (j + 1) % d
    return out


def at_pitch(base, semis):
    return base * 2 ** (semis / 12)


def plucked(notes, base, sec, rng, decay, bright, course=0.0, tremolo=0.0, body=None):
    """A phrase on a plucked instrument: (start, semitones above `base`, length). A double course rings a hair apart;
    a tremolo re-plucks long notes, as the pipa does."""
    out = [0.0] * n(sec)
    for at, semis, length in notes:
        f = at_pitch(base, semis)
        strokes = [0.0]
        if tremolo and length >= 0.6:
            strokes = [k * tremolo for k in range(int(length * 0.8 / tremolo))]
        for k, s in enumerate(strokes):
            ring = min(sec - at - s, length + decay * 1.5)
            if ring <= 0.05:
                continue
            level = 1.0 if k == 0 else 0.55
            mix(out, pluck(f, ring, rng, decay, bright), at + s, level)
            if course:
                mix(out, pluck(f * (1 + course), ring, rng, decay, bright), at + s + 0.004, level * 0.6)
    if body:
        mix(out, biquad(out, "bp", body, 1.2), 0, 0.5)
    return out


def blown(notes, base, sec, rng, breath, harm, vibrato=0.012, glide=0.07):
    """A phrase on a flute: one breath that glides from note to note, with vibrato on the long ones.
    A note may slide in from `from` semitones."""
    starts = [nt[0] for nt in notes]

    def at(t):
        k = max(0, bisect(starts, t) - 1)
        start, semis, length = notes[k][:3]
        slide = notes[k][3] if len(notes[k]) > 3 else None
        prev = notes[k - 1][1] if k else semis
        src = slide if slide is not None else prev
        u = (t - start) / (glide if slide is None else 0.25)
        s = semis + (src - semis) * max(0.0, 1 - u) ** 2 if u < 1 else semis
        held = max(0.0, t - start - 0.25)
        vib = vibrato * min(1.0, held / 0.4) * math.sin(TAU * 5.2 * t)
        lift = min(1.0, (t - start) / 0.06) if k == 0 or slide is not None else 1.0
        tail = start + length
        end = 1.0 if k + 1 < len(notes) or t < tail else max(0.0, 1 - (t - tail) / 0.4)
        swell = 0.85 + 0.15 * min(1.0, (t - start) / max(0.1, length))
        return at_pitch(base, s) * (1 + vib), lift * end * swell

    out, air, ph = [0.0] * n(sec), [0.0] * n(sec), 0.0
    for i in range(len(out)):
        f, a = at(i / SR)
        ph += TAU * f / SR
        out[i] = a * sum(h * math.sin((k + 1) * ph) for k, h in enumerate(harm))
        air[i] = a
    noise_ = biquad(noise(sec, rng), "bp", base * 4, 0.8)
    return mix(norm(out), norm([v * e for v, e in zip(noise_, air)]), 0, breath)


def drone(sa, sec, rng):
    """A tanpura behind the melody: Pa, Sa, Sa and the low Sa, round and round."""
    out, t = [0.0] * n(sec), 0.0
    for k in range(int(sec / 0.3) + 1):
        semis = (-5, 0, 0, -12)[k % 4]
        if t < sec - 0.2:
            mix(out, pluck(at_pitch(sa, semis), min(2.0, sec - t), rng, 2.5, 0.85), t, 1.0)
        t += 0.3 + (0.3 if k % 4 == 3 else 0)
    return norm(out)


def music(make, sec):
    def build(rng):
        out = make(rng, sec)
        return shape(reverb(norm(out), 0.25, 1.5, 1.0), fades(sec + 1.0, 0.05, 1.4))
    return build


# The east: Chinese pentatonic on D (gong mode). A pipa with tremolo, then a dizi.
EAST_PLUCK = [(0, 7, 0.3), (0.3, 9, 0.3), (0.6, 12, 0.7), (1.35, 9, 0.3), (1.65, 7, 0.3), (1.95, 4, 0.7), (2.7, 2, 0.3),
              (3.0, 4, 0.3), (3.3, 0, 1.4)]
EAST_FLUTE = [(0, 7, 0.6, 5), (0.6, 9, 0.3), (0.9, 7, 0.3), (1.2, 5, 0.8), (2.0, 2, 0.4), (2.4, 0, 0.4), (2.8, 5, 0.9, 2),
              (3.8, 2, 0.3), (4.1, 0, 1.3)]
# Persia and the west: maqam Hijaz on D for the oud; Bayati, with its E a quarter-tone flat, for the ney.
WEST_PLUCK = [(0, 0, 0.3), (0.3, 1, 0.3), (0.6, 4, 0.6), (1.2, 5, 0.3), (1.5, 7, 0.9), (2.4, 8, 0.3), (2.7, 7, 0.3),
              (3.0, 5, 0.3), (3.3, 4, 0.3), (3.6, 1, 0.6), (4.2, 0, 1.4)]
WEST_FLUTE = [(0, 7, 1.2, 5), (1.2, 8, 0.3), (1.5, 7, 0.3), (1.8, 5, 0.5), (2.3, 3, 0.4), (2.7, 1.5, 0.4), (3.1, 3, 0.3),
              (3.4, 1.5, 0.4), (3.8, 0, 1.6)]
# India: raga Yaman on the bansuri, raga Bhairav on a sitar, each over a tanpura.
INDIA_FLUTE = [(0, 4, 1.0, 2), (1.0, 2, 0.4), (1.4, 4, 0.4), (1.8, 6, 0.6), (2.4, 4, 0.4), (2.8, 2, 0.4), (3.2, -1, 0.5),
               (3.7, 2, 0.3), (4.0, 0, 1.5)]
INDIA_PLUCK = [(0, 0, 0.3), (0.3, 1, 0.5), (0.8, 4, 0.3), (1.1, 5, 0.3), (1.4, 7, 0.8), (2.2, 8, 0.5), (2.7, 7, 0.3),
               (3.0, 5, 0.3), (3.3, 4, 0.5), (3.8, 1, 0.5), (4.3, 0, 1.3)]

D4, D5 = 293.66, 587.33


def m_east_pluck(rng, sec):
    return plucked(EAST_PLUCK, D5, sec, rng, 0.9, 0.75, tremolo=0.075)


def m_east_flute(rng, sec):
    return blown(EAST_FLUTE, D5, sec, rng, 0.12, (1.0, 0.3, 0.15, 0.06, 0.04))


def m_west_pluck(rng, sec):
    return plucked(WEST_PLUCK, D4 / 2, sec, rng, 1.0, 0.4, course=0.0025, body=260)


def m_west_flute(rng, sec):
    return blown(WEST_FLUTE, D4, sec, rng, 0.35, (1.0, 0.18, 0.06), vibrato=0.008, glide=0.1)


def m_india_flute(rng, sec):
    sa = 277.18
    return mix(blown(INDIA_FLUTE, sa, sec, rng, 0.18, (1.0, 0.2, 0.07), glide=0.12), drone(sa / 2, sec, rng), 0, 0.25)


def m_india_pluck(rng, sec):
    sa = 138.59
    return mix(norm(plucked(INDIA_PLUCK, sa, sec, rng, 1.4, 0.9, course=0.004)), drone(sa, sec, rng), 0, 0.3)


# Cues are mixed louder than ambience and music; all stay well under Herdr's own sounds.
CUES = {"bell": s_bell, "setout": s_setout, "camp": s_camp, "crack": s_crack, "vultures": s_vultures,
        "sandstorm": lambda r: s_storm(r, False), "snowstorm": lambda r: s_storm(r, True), "horn": s_horn,
        "drums": s_drums, "trade": s_trade, "arrive": s_arrive}
AIRS = {"wind": a_wind, "gale": a_gale, "river": a_river, "town": a_town, "crickets": a_crickets, "owl": a_owl,
        "cuckoo": a_cuckoo, "road": a_road, "bells": a_bells, "creak": a_creak, "mountain": a_mountain,
        "river-far": a_river_far, "river-near": a_river_near, "market": a_market, "waves": a_waves, "sails": a_sails,
        "campfire": a_campfire, "groan": a_groan, "whinny": a_whinny, "sheep": a_sheep, "birds": a_birds,
        **{f"steps-{beast}-{ground}": steps(ground, beast) for beast in ("camel", "horse", "foot")
           for ground in ("sand", "stone", "snow", "grass")}}
MUSIC = {"music-east-pluck": music(m_east_pluck, 5.5), "music-east-flute": music(m_east_flute, 5.8),
         "music-west-pluck": music(m_west_pluck, 6.0), "music-west-flute": music(m_west_flute, 5.8),
         "music-india-pluck": music(m_india_pluck, 6.0), "music-india-flute": music(m_india_flute, 5.8)}
# Within a family some sit back: the far river and the calls of animals a way off.
TRIM = {"river-far": 0.5, "river": 0.75, "groan": 0.8, "whinny": 0.75, "sheep": 0.75, "birds": 0.7, "creak": 0.85}
# Each sound at every volume a setting offers; medium is the level the mod has always played.
LEVELS = {"low": 0.5, "medium": 1.0, "high": 1.7}
# Ambience and music are soft and long, so they keep well at a lower rate and quality than the cues.
FAMILIES = ((CUES, 0.12, ["-V", "4"]), (AIRS, 0.06, ["-V", "6", "--resample", "24"]), (MUSIC, 0.045, ["-V", "6", "--resample", "24"]))


def loudest(x, win=0.3):
    """The loudness of the loudest stretch, so a short clank and a long wind come out at the same level."""
    w, best = n(win), 0.0
    for i in range(0, max(1, len(x) - w), w // 2):
        part = x[i:i + w]
        best = max(best, math.sqrt(sum(v * v for v in part) / len(part)))
    return best


def save(name, x, level, encode, tmp):
    loud = loudest(x)
    for volume, k in LEVELS.items():
        y = [v * level * k / loud for v in x]
        top = max(abs(v) for v in y)
        if top > 0.85:
            y = [v * 0.85 / top for v in y]
        path = os.path.join(tmp, f"{volume}-{name}.wav")
        with wave.open(path, "wb") as f:
            f.setnchannels(1)
            f.setsampwidth(2)
            f.setframerate(SR)
            f.writeframes(b"".join(int(max(-1, min(1, v)) * 32767).to_bytes(2, "little", signed=True) for v in y))
        subprocess.run(["lame", "--quiet", "--noreplaygain", "-m", "m", *encode, path,
                        os.path.join(OUT, volume, f"{name}.mp3")], check=True)


def main():
    if not shutil.which("lame"):
        sys.exit("lame is needed to make the MP3s (brew install lame)")
    only = set(sys.argv[1:])
    if not only:
        shutil.rmtree(OUT, ignore_errors=True)
    for volume in LEVELS:
        os.makedirs(os.path.join(OUT, volume), exist_ok=True)
    count = 0
    with tempfile.TemporaryDirectory() as tmp:
        for table, level, encode in FAMILIES:
            for name, make in table.items():
                if only and name not in only:
                    continue
                save(name, make(Random(name)), level * TRIM.get(name, 1.0), encode, tmp)
                count += 1
    print(f"{count} sounds at {len(LEVELS)} volumes in {os.path.relpath(OUT)}")


if __name__ == "__main__":
    main()
