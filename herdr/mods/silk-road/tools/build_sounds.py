#!/usr/bin/env python3
"""Builds sounds/: the cues and the ambience of the road, made from noise, decaying partials and filters.
The standard library makes each sound; lame turns it into an MP3. The same input always gives the same files."""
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
    return lambda t: min(1.0, t / fin if fin else 1.0, (sec - t) / fout if fout else 1.0)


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
    return shape(out, fades(sec, 1.2, 1.6))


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
    return shape(out, fades(sec, 1.0, 1.4))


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
    return shape(out, fades(sec, 1.0, 1.6))


# Cues are mixed louder than ambience; both stay well under Herdr's own sounds.
CUES = {"bell": s_bell, "setout": s_setout, "camp": s_camp, "crack": s_crack, "vultures": s_vultures,
        "sandstorm": lambda r: s_storm(r, False), "snowstorm": lambda r: s_storm(r, True), "horn": s_horn,
        "drums": s_drums, "trade": s_trade, "arrive": s_arrive}
AIRS = {"wind": a_wind, "gale": a_gale, "river": a_river, "town": a_town, "crickets": a_crickets, "owl": a_owl,
        "cuckoo": a_cuckoo, "road": a_road}


def loudest(x, win=0.3):
    """The loudness of the loudest stretch, so a short clank and a long wind come out at the same level."""
    w, best = n(win), 0.0
    for i in range(0, max(1, len(x) - w), w // 2):
        part = x[i:i + w]
        best = max(best, math.sqrt(sum(v * v for v in part) / len(part)))
    return best


def save(name, x, level, tmp):
    gain = level / loudest(x)
    x = [v * gain for v in x]
    top = max(abs(v) for v in x)
    if top > 0.85:
        x = [v * 0.85 / top for v in x]
    path = os.path.join(tmp, f"{name}.wav")
    with wave.open(path, "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(SR)
        f.writeframes(b"".join(int(max(-1, min(1, v)) * 32767).to_bytes(2, "little", signed=True) for v in x))
    subprocess.run(["lame", "--quiet", "--noreplaygain", "-m", "m", "-V", "4", path, os.path.join(OUT, f"{name}.mp3")], check=True)


def main():
    if not shutil.which("lame"):
        sys.exit("lame is needed to make the MP3s (brew install lame)")
    shutil.rmtree(OUT, ignore_errors=True)
    os.makedirs(OUT)
    with tempfile.TemporaryDirectory() as tmp:
        for table, level in ((CUES, 0.12), (AIRS, 0.06)):
            for name, make in table.items():
                save(name, make(Random(name)), level, tmp)
    print(f"{len(CUES) + len(AIRS)} sounds in {os.path.relpath(OUT)}")


if __name__ == "__main__":
    main()
