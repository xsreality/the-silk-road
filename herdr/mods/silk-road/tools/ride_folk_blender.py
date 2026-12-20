"""Renders the townsfolk of Ride Along's cities, dressed in the manner of each region, for tools/ride_folk.py to shade
into pixel art.

Runs inside Blender: blender -b --factory-startup -P tools/ride_folk_blender.py -- OUT [KEY ...]. For each person it
writes the passes of one shoot to OUT/KEY: twelve frames of walking and one standing, with poses.json naming each."""
import math
import sys
from pathlib import Path

import numpy as np
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ride_blender import UP, EAST
from ride_famous_blender import (TAU, NEAR, Man, Prop, Drape, Traveller, build_walker, ball, box, cone, ring, rod, sheet,
                                 textured, pattern, mat, hexrgb, turban, straw_hat, futou, braid, cloak, grip)


def headcloth(man, m, length=0.36, r=0.13, spread=0.06, face=65):
    """A cloth over the crown, falling round the back of the head to `length` below it, open `face` degrees either side
    of the face."""
    s, c = man.scale, man.crown

    def at(u, v):
        a = math.radians(face + u * (360 - 2 * face))
        rr = (r + spread * v) * s
        cx = c.x - 0.03 * s - 0.04 * v * s
        return Vector((cx + math.cos(a) * rr * 0.95, math.sin(a) * rr, c.z + 0.02 * s - length * v * s))
    o = sheet("headcloth", 16, 6, at, m)
    cap = ball(c - EAST * 0.03 * s + UP * 0.0 * s, (0.13 * s, r * s, 0.07 * s), m)
    man.head(o, cap)
    return o


def stripes(name, colours, w=48, h=48, wide=3):
    """Bands of colour running down the cloth."""
    c = np.array([hexrgb(x) for x in colours])
    px = c[(np.arange(w) // wide) % len(c)][None].repeat(h, 0)
    return textured(name, px + np.random.default_rng(3).normal(0, 3, px.shape))


def apron(man, m, top, bottom, r_top, r_bottom, a0=-115, a1=20):
    """A cloth wrapped from angle a0 to a1 (0 ahead, -90 toward the viewer) over a robe, swinging with the legs."""
    s = man.scale
    cx = man.hips.x - 0.01

    def at(u, v):
        a = math.radians(a0 + (a1 - a0) * u)
        z = top + (bottom - top) * v
        rr = (r_top + (r_bottom - r_top) * v) * s + 0.012
        return Vector((cx + rr * math.cos(a) * 0.95, rr * math.sin(a), z))
    o = sheet("apron", 8, 8, at, m)
    man.bind(o)
    return o


def jar_prop(body="#b0623a", r=0.09, tall=0.2, lip="#8a4a2a"):
    p = Prop("jar")
    p.add(ball((0, 0, tall * 0.45), (r, r, tall * 0.5), body))
    p.add(cone((0, 0, tall * 0.85), (0, 0, tall * 1.1), r * 0.45, r * 0.55, lip, verts=12))
    return p


def basket_prop(r=0.16, tall=0.1, hexa="#b08a4a", load=None):
    p = Prop("basket")
    p.add(cone((0, 0, 0), (0, 0, tall), r * 0.75, r, hexa, verts=16))
    if load:
        for k in range(5):
            a = k / 5 * TAU
            p.add(ball((math.cos(a) * r * 0.45, math.sin(a) * r * 0.45, tall + 0.02), (r * 0.32,) * 3, load[k % len(load)]))
    return p


class Folk(Traveller):
    mounted = False


class OnHead(Folk):
    """Carries something on the head, steadied with the right hand."""

    def thing(self):
        raise NotImplementedError

    def kit(self, man):
        self.load = self.thing()

    def walk_arms(self, man, phase):
        man.arm_to("R", (0.05, -0.45, 0.75), (-0.1, 0.25, 1))

    def stand_arms(self, man):
        self.walk_arms(man, 0)

    def place(self, man, pose, phase):
        self.load.put(man.top() - UP * 0.07 * man.scale, phase=phase, sway=0.2)


# Chang'an and the towns of China: a clerk in a black futou and round-collared robe, a woman in a high-waisted skirt
# with a scarf over her arms, a porter with a carrying pole.

class HanMan(Folk):
    def dress(self):
        man = Man(skin="#dcae86", coat="#5a6a9a", trousers="#2a2a30", boots="#1a1614", brows="#1a1210", scale=0.93)
        man.skirt(man.hips.z + 0.06, 0.14, 0.17, 0.25, "#5a6a9a", hem="#3a4670", hem_h=0.04, name="robe")
        man.band(man.waist.z + 0.02, 0.04, "#2a2226")
        for side in "RL":
            man.sleeve(side, 0.05, 0.1, "#5a6a9a")
        futou(man, ties=False)
        man.beard("#1a1210", length=0.05, width=0.03)
        return man


class HanWoman(Folk):
    def dress(self):
        man = Man(skin="#ecc4a0", coat="#d07a86", trousers="#3a7a5a", boots="#5a1a1a", brows="#1a1210", scale=0.86)
        man.skirt(man.chest.z - 0.02, 0.05, 0.15, 0.27, "#3a7a5a", hem="#e0b04a", hem_h=0.03, name="skirt")
        man.band(man.chest.z - 0.02, 0.035, "#e0b04a", bone_name="Chest", out=0.025, name="sash")
        for side in "RL":
            man.sleeve(side, 0.05, 0.1, "#d07a86")
        man.hair("#141012", back=0.03, knot=0.06)
        s = man.scale
        man.head(ball(man.crown + UP * 0.1 * s - EAST * 0.02, (0.04, 0.07, 0.05), "#141012"),
                 ball(man.crown + UP * 0.08 * s + EAST * 0.03 + NEAR * 0.05, (0.015,) * 3, "#e0b04a"))

        def scarf(phase, ctx):
            speed = ctx if ctx is not None else 1.0

            def at(u, v):
                a = (u - 0.5) * math.pi
                base = man.b("Neck") + Vector((-math.cos(a) * 0.09, -math.sin(a) * 0.16, -0.03 - abs(math.sin(a)) * 0.05)) * s
                return base - EAST * (0.12 + 0.3 * speed) * v * v - UP * 0.4 * v + UP * 0.04 * speed * math.sin(TAU * phase - v * 4) * v
            return at
        man.drapes.append(Drape("pibo", 8, 6, scarf, mat("#f0e2b0")))
        return man


class Porter(Folk):
    def dress(self):
        man = Man(skin="#b07a50", coat="#8a7a58", trousers="#4a4a52", boots="#5a4030", brows="#2a2018", scale=0.92, bare=True)
        man.skirt(man.hips.z + 0.05, man.hips.z - 0.2, 0.17, 0.21, "#8a7a58", name="jacket")
        man.band(man.waist.z + 0.02, 0.04, "#3a3028")
        straw_hat(man, r=0.27, tall=0.13)
        return man

    def kit(self, man):
        self.pole = Prop("pole")
        # The pole lies along the prop's z; its x points down.
        self.pole.add(rod((0, 0, -0.58), (0, 0, 0.58), 0.016, "#8a6a32"))
        for z, load in ((0.5, "#d8a040"), (-0.5, "#6a8a3a")):
            self.pole.hang(cone((0.42, 0, z), (0.26, 0, z), 0.1, 0.12, "#b08a4a", verts=14), (0, 0, z), 8)
            self.pole.hang(ball((0.26, 0, z), (0.05, 0.1, 0.1), load), (0, 0, z), 8)
            for y in (0.1, -0.1):
                self.pole.hang(rod((0, 0, z), (0.27, y, z), 0.005, "#5a4a30"), (0, 0, z), 8)

    def walk_arms(self, man, phase):
        man.arm_to("R", (0.1, -0.4, 0.4), (0.9, 0.1, 0.25))
        man.arm_to("L", (0.3, 0.3, -1), (1, -0.25, 0.2))

    def stand_arms(self, man):
        self.walk_arms(man, 0)

    def place(self, man, pose, phase):
        sh = man.b("UpperArm.R")
        self.pole.put(sh + UP * 0.06 + NEAR * 0.03, z=(1, 0, 0.04 * math.sin(TAU * phase * 2)), x=(0, 0, -1), phase=phase,
                      sway=1 if pose == "walk" else 0.2)


# The oasis towns of the Tarim: a man in a white felt cap and belted coat, a woman in striped silk with long braids
# and a basket of fruit.

class TarimMan(Folk):
    def dress(self):
        man = Man(skin="#c89468", coat="#8a3a2a", trousers="#3a3230", boots="#1e1814", brows="#1e1410", scale=0.93)
        man.skirt(man.hips.z + 0.05, 0.42, 0.17, 0.24, "#8a3a2a", hem="#d8c8a0", hem_h=0.04, name="coat")
        man.band(man.waist.z + 0.02, 0.045, "#2a1e16")
        s, c = man.scale, man.crown
        man.head(cone(c - UP * 0.05 * s, c + UP * 0.16 * s - EAST * 0.03 * s, 0.12 * s, 0.06 * s, "#ece4d0", verts=16),
                 ring(c - UP * 0.04 * s, 0.12 * s, 0.03 * s, UP, "#3a2a22"))
        man.beard("#1e1410", length=0.1, width=0.05)
        return man


class TarimWoman(Folk):
    def dress(self):
        silk = stripes("atlas", ["#c8304a", "#e8c040", "#2a6a9a", "#f0e8d0"], wide=2)
        man = Man(skin="#d8a87e", coat="#c8304a", trousers="#2a2a3a", boots="#3a2418", brows="#1a1210", scale=0.85)
        man.skirt(man.chest.z - 0.04, 0.14, 0.15, 0.25, silk, name="dress")
        for side in "RL":
            man.sleeve(side, 0.045, 0.06, "#c8304a")
        man.hair("#141012", back=0.03)
        braid(man, "#141012", 0.42)
        s, c = man.scale, man.crown
        man.head(cone(c - UP * 0.03 * s, c + UP * 0.05 * s, 0.1 * s, 0.09 * s, "#2a6a5a", verts=4))
        return man

    def kit(self, man):
        self.basket = basket_prop(0.14, 0.12, "#a07a40", ["#e8b030", "#c8503a", "#8aa040"])

    def walk_arms(self, man, phase):
        man.arm_to("R", (0.2, -0.45, -0.6), (0.8, 0.3, 0.2))

    def stand_arms(self, man):
        self.walk_arms(man, 0)

    def place(self, man, pose, phase):
        self.basket.put(man.hand("R") + NEAR * 0.05 - UP * 0.04, phase=phase, sway=0.3)


# Tibet: a man in a sheepskin chuba with a wide sash and a fur hat, spinning a prayer wheel; a woman with a striped
# apron over her dark chuba and coral in her braids.

class TibetMan(Folk):
    def dress(self):
        man = Man(skin="#a0603c", coat="#6a2a22", trousers="#3a2a24", boots="#4a2a1e", brows="#1e1410", scale=0.93)
        man.skirt(man.hips.z + 0.08, 0.34, 0.19, 0.27, "#6a2a22", hem="#e8dcc0", hem_h=0.05, name="chuba")
        man.band(man.waist.z + 0.03, 0.07, "#c8a040", out=0.025, name="sash")
        for side in "RL":
            man.sleeve(side, 0.06, 0.09, "#6a2a22")
        s, c = man.scale, man.crown
        man.head(ball(c - EAST * 0.02 * s + UP * 0.02 * s, (0.12 * s, 0.12 * s, 0.1 * s), "#b07a3a"),
                 ring(c - UP * 0.04 * s - EAST * 0.02 * s, 0.125 * s, 0.035 * s, (0.1, 0, 1), "#ece2c8"))
        return man

    def kit(self, man):
        self.wheel = Prop("wheel")
        self.wheel.add(rod((0, 0, 0), (0, 0, 0.28), 0.012, "#5a3a22"))
        self.wheel.add(cone((0, 0, 0.26), (0, 0, 0.38), 0.05, 0.05, "#c8a040", verts=12))
        self.wheel.add(ball((0, 0, 0.4), (0.015,) * 3, "#c8a040"))

    def walk_arms(self, man, phase):
        man.arm_to("R", (0.25, -0.35, -0.8), (0.85, 0.15, 0.45))

    def stand_arms(self, man):
        self.walk_arms(man, 0)

    def place(self, man, pose, phase):
        grip(self.wheel, man, "R", 0.02, z=(0.05, 0, 1), phase=phase, sway=0)


class TibetWoman(Folk):
    def dress(self):
        rainbow = stripes("pangden", ["#b0302a", "#e0a030", "#2a6a4a", "#2a4a8a", "#f0e8d0"], wide=2)
        man = Man(skin="#a8683e", coat="#3a2e2a", trousers="#3a2e2a", boots="#4a2a1e", brows="#1e1410", scale=0.85)
        man.skirt(man.hips.z + 0.06, 0.04, 0.17, 0.26, "#3a2e2a", name="chuba")
        apron(man, rainbow, man.waist.z, 0.12, 0.18, 0.26)
        for side in "RL":
            man.sleeve(side, 0.05, 0.07, "#8a2a2a")
        man.hair("#141012", back=0.03)
        braid(man, "#141012", 0.5)
        s, c = man.scale, man.crown
        man.head(*[ball(c + Vector((-0.05 - 0.04 * k, 0, -0.02 * k)) * s + NEAR * 0.05 * s, (0.022 * s,) * 3,
                        ["#c83a2a", "#3aa08a", "#c83a2a"][k]) for k in range(3)])
        return man


# Samarkand and the Persian towns: a Sogdian merchant in a tall cap and a patterned kaftan with a bale on his back, a
# woman in a long veil with a jug on her shoulder.

class Sogdian(Folk):
    def dress(self):
        silk = textured("kaftan", pattern("roundels", ["#2a6a6a", "#e0b04a", "#f4e0a0"], 60, 40, seed=11))
        man = Man(skin="#d0a07a", coat="#2a6a6a", trousers="#6a3a2a", boots="#1a1614", brows="#1e1410", scale=0.94)
        man.skirt(man.hips.z + 0.06, 0.4, 0.17, 0.25, silk, hem="#8a2a2a", hem_h=0.04, name="kaftan")
        man.band(man.waist.z + 0.02, 0.04, "#2a1e16")
        man.band(man.chest.z + 0.06, 0.06, "#8a2a2a", bone_name="Chest", name="lapel")
        s, c = man.scale, man.crown
        man.head(cone(c - UP * 0.05 * s, c + UP * 0.22 * s - EAST * 0.06 * s, 0.115 * s, 0.015, "#ece4d0", verts=14),
                 ring(c - UP * 0.045 * s, 0.115 * s, 0.022 * s, UP, "#8a2a2a"))
        man.beard("#2a1a14", length=0.11, width=0.05)
        bale = box(man.chest - EAST * 0.2 - UP * 0.05, (0.09, 0.13, 0.13), "#c8a868", bevel=0.03)
        cord = ring(man.chest - EAST * 0.2 - UP * 0.05, 0.135, 0.008, EAST, "#5a3a22")
        man.on("Chest", bale, cord)
        return man


class PersianWoman(Folk):
    def dress(self):
        man = Man(skin="#d8a880", coat="#7a4a8a", trousers="#4a2a5a", boots="#3a2418", brows="#1a1210", scale=0.86)
        man.skirt(man.hips.z + 0.06, 0.03, 0.16, 0.27, "#7a4a8a", hem="#d8a443", hem_h=0.03, name="robe")
        for side in "RL":
            man.sleeve(side, 0.05, 0.07, "#7a4a8a")
        headcloth(man, "#ece4d4", length=0.75, spread=0.1)
        return man

    def kit(self, man):
        self.jar = jar_prop("#c07a48", 0.085, 0.22, "#9a5a32")

    def walk_arms(self, man, phase):
        man.arm_to("R", (0.15, -0.3, -1), (0.4, -0.2, -1))

    def stand_arms(self, man):
        self.walk_arms(man, 0)

    def place(self, man, pose, phase):
        self.jar.put(man.hand("R") - UP * 0.24 + NEAR * 0.04, phase=phase, sway=0.3)


# India: a man in a white dhoti and saffron turban, bare-footed; a woman in a red sari with its end over her head and
# a brass pot on it.

class IndiaMan(Folk):
    def dress(self):
        man = Man(skin="#8a5636", coat="#efe8d8", trousers="#8a5636", boots="#8a5636", brows="#1a1210", scale=0.92, bare=True)
        man.skirt(man.hips.z + 0.06, 0.28, 0.17, 0.22, "#f4eedf", hem="#c8a040", hem_h=0.03, name="dhoti")
        man.band(man.chest.z + 0.08, 0.05, "#a83a2a", bone_name="Chest", name="shawl")
        turban(man, "#e0902a", band="#c8302a")
        man.beard("#1a1210", length=0.05, width=0.04)
        return man


class IndiaWoman(OnHead):
    def dress(self):
        man = Man(skin="#946040", coat="#d8a443", trousers="#a8222a", boots="#946040", brows="#1a1210", scale=0.85, bare=True)
        man.skirt(man.chest.z - 0.06, 0.03, 0.15, 0.26, "#a8222a", hem="#e0b04a", hem_h=0.04, name="sari")
        man.band(man.chest.z - 0.02, 0.12, "#a8222a", bone_name="Chest", out=0.02, tilt=0.06, name="pallu")
        headcloth(man, "#a8222a", length=0.42, spread=0.07)
        return man

    def thing(self):
        return jar_prop("#c8a040", 0.1, 0.18, "#a88030")


# Baghdad and Syria: a man in a white thobe, a chequered headcloth and a brown cloak; a woman in a dark abaya with a
# basket of bread on her head.

class ArabMan(Folk):
    def dress(self):
        cloth = textured("keffiyeh", pattern("checks", ["#ece6da", "#b0302a"], 32, 32, seed=4))
        man = Man(skin="#b8845a", coat="#ece6da", trousers="#ece6da", boots="#6a4a2a", brows="#1a1210", scale=0.94)
        man.skirt(man.hips.z + 0.08, 0.05, 0.17, 0.25, "#ece6da", name="thobe")
        headcloth(man, cloth, length=0.38, spread=0.08)
        s, c = man.scale, man.crown
        man.head(ring(c - UP * 0.02 * s - EAST * 0.03 * s, 0.13 * s, 0.016 * s, (0.15, 0, 1), "#16141a"))
        man.beard("#1a1210", length=0.1, width=0.05)
        cloak(man, mat("#7a5230"), length=0.95, drag=0.12, wave=0.03, width=1.05)
        return man


class ArabWoman(OnHead):
    def dress(self):
        man = Man(skin="#c08c62", coat="#2a2430", trousers="#2a2430", boots="#1a1614", brows="#1a1210", scale=0.86)
        man.skirt(man.hips.z + 0.06, 0.02, 0.17, 0.28, "#2a2430", hem="#4a3a5a", hem_h=0.03, name="abaya")
        for side in "RL":
            man.sleeve(side, 0.05, 0.08, "#2a2430")
        headcloth(man, "#2a2430", length=0.5, spread=0.08)
        return man

    def thing(self):
        return basket_prop(0.17, 0.08, "#b08a4a", ["#d8a860", "#c89450"])


# Constantinople and Anatolia: a man in a short tunic with dark stripes and a pinned blue cloak; a woman in a long
# stola with a veil over her hair.

class ByzMan(Folk):
    def dress(self):
        man = Man(skin="#d4a07a", coat="#e0d4b8", trousers="#5a4a3a", boots="#3a2418", brows="#2a1a14", scale=0.93)
        man.skirt(man.hips.z + 0.06, 0.44, 0.17, 0.24, "#e0d4b8", hem="#8a2a3a", hem_h=0.04, front="#8a2a3a", name="tunic")
        man.band(man.waist.z + 0.02, 0.035, "#5a3a22")
        man.hair("#2a1a14", back=0.03)
        man.beard("#2a1a14", length=0.09, width=0.05)
        cloak(man, mat("#2a4a7a"), length=0.7, drag=0.2, wave=0.04, width=0.9)
        s = man.scale
        man.on("Chest", ball(man.b("UpperArm.R") + UP * 0.02 + NEAR * 0.08 * s, (0.022,) * 3, "#e0b04a"))
        return man


class ByzWoman(Folk):
    def dress(self):
        man = Man(skin="#e0b090", coat="#6a8aa8", trousers="#6a8aa8", boots="#5a1a1a", brows="#1a1210", scale=0.86)
        man.skirt(man.hips.z + 0.06, 0.02, 0.16, 0.27, "#6a8aa8", hem="#c8a050", hem_h=0.03, name="stola")
        for side in "RL":
            man.sleeve(side, 0.045, 0.06, "#6a8aa8")
        headcloth(man, "#b8704a", length=0.62, spread=0.12)
        return man

    def walk_arms(self, man, phase):
        man.arm_to("L", (0.25, 0.3, -1), (0.9, -0.3, 0.4))

    def stand_arms(self, man):
        self.walk_arms(man, 0)


FOLK = {
    "han-man": HanMan, "han-woman": HanWoman, "porter": Porter, "tarim-man": TarimMan, "tarim-woman": TarimWoman,
    "tibet-man": TibetMan, "tibet-woman": TibetWoman, "sogdian": Sogdian, "persian-woman": PersianWoman,
    "india-man": IndiaMan, "india-woman": IndiaWoman, "arab-man": ArabMan, "arab-woman": ArabWoman,
    "byz-man": ByzMan, "byz-woman": ByzWoman,
}

if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:]
    out = Path(argv[0])
    for key in argv[1:] or FOLK:
        build_walker(FOLK[key](), out, key)
