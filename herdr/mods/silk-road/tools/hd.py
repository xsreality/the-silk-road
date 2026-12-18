"""Things modelled in small cubes and rendered to pixel art, at twice the fineness of the map's ground.

Each pixel looks along one ray into the model. What it meets is lit from the top left, shaded where other
parts stand in the light, darkened in corners, textured by its material and drawn in seven tones.
A model's units are half a map pixel: x runs right and down the picture, y left and down, z up."""
import colorsys
import math

BAYER = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]
SUN = (-0.30, 0.42, 0.86)
SUN = tuple(v / math.sqrt(sum(q * q for q in SUN)) for v in SUN)


def tone(c, t):
    """Darker (t < 0) or lighter (t > 0): shadows drift toward blue-violet and deepen, lit parts toward yellow."""
    h, s, v = colorsys.rgb_to_hsv(*(int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)))
    k = abs(t)
    turn = (((250 if t < 0 else 48) - h * 360 + 180) % 360 - 180) * 0.2 * k
    if t < 0:
        s, v = min(1.0, s * (1 + 0.25 * k) + 0.04 * k), v * (1 - 0.72 * k)
    else:
        s, v = s * (1 - 0.45 * k), v + (1.0 - v) * 0.75 * k
    return "#" + "".join(f"{round(x * 255):02x}" for x in colorsys.hsv_to_rgb(((h * 360 + turn) % 360) / 360, max(0.0, min(1.0, s)), max(0.0, min(1.0, v))))


def hash3(a, b, c, seed=0):
    n = (a * 73856093) ^ (b * 19349663) ^ (c * 83492791) ^ (seed * 2654435761)
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((n ^ (n >> 16)) & 0xFFFF) / 65535


def noise3(x, y, z, cell, seed=0):
    """Smooth noise in space, 0 to 1, changing over about one cell."""
    x, y, z = x / cell, y / cell, z / cell
    i, j, k = math.floor(x), math.floor(y), math.floor(z)
    fx, fy, fz = ((t - q) ** 2 * (3 - 2 * (t - q)) for t, q in ((x, i), (y, j), (z, k)))
    total = 0.0
    for dk, wz in ((0, 1 - fz), (1, fz)):
        for dj, wy in ((0, 1 - fy), (1, fy)):
            for di, wx in ((0, 1 - fx), (1, fx)):
                total += hash3(i + di, j + dj, k + dk, seed) * wx * wy * wz
    return total


class Mat:
    """A material: seven tones from one colour, a texture, and whether its faces are flat or rounded.
    One that glows keeps a fixed tone by day and is lit after dark. A fine one, like twigs, gets no outline."""

    def __init__(self, base, tex=None, flat=True, glow=None, outline=True):
        self.ramp = [tone(base, t) for t in (-1, -0.7, -0.38, 0, 0.3, 0.6, 0.9)]
        self.base, self.tex, self.flat, self.glow, self.outline = base, tex, flat, glow, outline
        self.edge, self.rim = tone(base, -1.45), tone(base, -1.15)

    def turned(self):
        """The same material for a model whose x and y have changed over."""
        tex = self.tex
        return Mat(self.base, tex and (lambda P, n: tex((P[1], P[0], P[2]), (n[1], n[0], n[2]))), self.flat, self.glow, self.outline)


class Vol:
    def __init__(self, x0, x1, y0, y1, z1):
        self.ox, self.oy, self.X, self.Y, self.Z = x0, y0, x1 - x0, y1 - y0, z1
        self.m = bytearray(self.X * self.Y * self.Z)

    def at(self, x, y, z):
        i, j, k = math.floor(x - self.ox), math.floor(y - self.oy), math.floor(z)
        if 0 <= i < self.X and 0 <= j < self.Y and 0 <= k < self.Z:
            return self.m[i + self.X * (j + self.Y * k)]
        return 0

    def fill(self, x0, x1, y0, y1, z0, z1, mat, test=None):
        for k in range(max(0, math.floor(z0)), min(self.Z, math.ceil(z1))):
            for j in range(max(0, math.floor(y0 - self.oy)), min(self.Y, math.ceil(y1 - self.oy))):
                row, y = self.X * (j + self.Y * k), j + self.oy + 0.5
                for i in range(max(0, math.floor(x0 - self.ox)), min(self.X, math.ceil(x1 - self.ox))):
                    if test is None or test(i + self.ox + 0.5, y, k + 0.5):
                        self.m[i + row] = mat

    def box(self, x0, x1, y0, y1, z0, z1, mat):
        self.fill(x0, x1, y0, y1, z0, z1, mat)

    def put(self, x, y, z, mat):
        i, j, k = math.floor(x - self.ox), math.floor(y - self.oy), math.floor(z)
        if 0 <= i < self.X and 0 <= j < self.Y and 0 <= k < self.Z:
            self.m[i + self.X * (j + self.Y * k)] = mat

    def column(self, x, y, z0, z1, mat):
        for k in range(max(0, math.floor(z0)), math.ceil(z1)):
            self.put(x, y, k, mat)

    def paint(self, x0, x1, y0, y1, z0, z1, mat, only=None, test=None):
        """Recolours what is already there, or only the cubes of one material."""
        self.fill(x0, x1, y0, y1, z0, z1, mat,
                  lambda x, y, z: (self.at(x, y, z) == only if only else self.at(x, y, z) != 0) and (test is None or test(x, y, z)))

    def land(self, x0, x1, y0, y1, height, mat, base=0):
        """Ground that rises: every column is filled up to height(x, y)."""
        for j in range(max(0, math.floor(y0 - self.oy)), min(self.Y, math.ceil(y1 - self.oy))):
            for i in range(max(0, math.floor(x0 - self.ox)), min(self.X, math.ceil(x1 - self.ox))):
                top = height(i + self.ox + 0.5, j + self.oy + 0.5)
                for k in range(max(0, math.floor(base)), min(self.Z, math.ceil(top))):
                    self.m[i + self.X * (j + self.Y * k)] = mat

    def ball(self, cx, cy, cz, rx, ry, rz, mat):
        self.fill(cx - rx, cx + rx, cy - ry, cy + ry, cz - rz, cz + rz, mat,
                  lambda x, y, z: ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 + ((z - cz) / rz) ** 2 <= 1)

    def blob(self, cx, cy, cz, rx, ry, rz, mat, seed=0, rough=0.3, cell=3.0):
        """A ball with a lumpy surface, like a crown of leaves or a boulder."""
        pad = 1 + rough
        self.fill(cx - rx * pad, cx + rx * pad, cy - ry * pad, cy + ry * pad, cz - rz * pad, cz + rz * pad, mat,
                  lambda x, y, z: ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 + ((z - cz) / rz) ** 2
                  <= 1 + (noise3(x, y, z, cell, seed) - 0.5) * 2 * rough)

    def limb(self, a, b, r, mat, r1=None):
        """A rounded bar from a to b, r thick at a and r1 at b."""
        n = max(1, math.ceil(math.dist(a, b) * 2))
        for s in range(n + 1):
            t = s / n
            rr = r + ((r if r1 is None else r1) - r) * t
            self.ball(*(a[q] + (b[q] - a[q]) * t for q in range(3)), rr, rr, rr, mat)

    def open(self, face, c, at, hw, z0, z1, mat, deep=1):
        """A square door or window set into a wall facing +y ("y") or +x ("x")."""
        for lo, hi, m in ((at - deep, at, 0), (at - deep - 1, at - deep, mat)):
            if face == "y":
                self.box(c - hw, c + hw, lo, hi, z0, z1, m)
            else:
                self.box(lo, hi, c - hw, c + hw, z0, z1, m)

    def turned(self):
        """The same model with x and y changed over: what faced down and left now faces down and right."""
        t = Vol(self.oy, self.oy + self.Y, self.ox, self.ox + self.X, self.Z)
        for k in range(self.Z):
            for j in range(self.Y):
                base = self.X * (j + self.Y * k)
                row = self.m[base:base + self.X]
                if any(row):
                    for i, val in enumerate(row):
                        if val:
                            t.m[j + t.X * (i + t.Y * k)] = val
        return t

    def cyl(self, cx, cy, r, z0, z1, mat):
        self.fill(cx - r, cx + r, cy - r, cy + r, z0, z1, mat, lambda x, y, z: (x - cx) ** 2 + (y - cy) ** 2 <= r * r)

    def cone(self, cx, cy, r, z0, z1, mat):
        self.fill(cx - r, cx + r, cy - r, cy + r, z0, z1, mat,
                  lambda x, y, z: (x - cx) ** 2 + (y - cy) ** 2 <= (r * (1 - (z - z0) / (z1 - z0))) ** 2)

    def pyramid(self, cx, cy, r, z0, z1, mat):
        self.fill(cx - r, cx + r, cy - r, cy + r, z0, z1, mat,
                  lambda x, y, z: max(abs(x - cx), abs(y - cy)) <= r * (1 - (z - z0) / (z1 - z0)))

    def dome(self, cx, cy, cz, rx, ry, rz, mat, half=None, bulge=1.0):
        """The upper half of a ball. A bulge above 1 swells it past its foot, like the domes of Samarkand."""
        def test(x, y, z):
            if half == "+x" and x < cx or half == "-x" and x > cx or half == "+y" and y < cy or half == "-y" and y > cy:
                return False
            t = (z - cz) / rz
            k = 1 + (bulge - 1) * math.sin(min(1.0, t * 2.2) * math.pi) if bulge != 1 else 1
            return ((x - cx) / (rx * k)) ** 2 + ((y - cy) / (ry * k)) ** 2 + t ** 2 <= 1
        self.fill(cx - rx * bulge, cx + rx * bulge, cy - ry * bulge, cy + ry * bulge, cz, cz + rz, mat, test)

    def roof(self, x0, x1, y0, y1, z0, ztop, mat, axis="x", hip=0.0, curve=1.0, th=3, under=None, eave=0):
        """A shell of roof over a rectangle, its ridge along an axis. A curve above 1 sweeps the eaves up.
        With a material under it, the walls are carried up to the roof, set in from its edge by the eave."""
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        hw, hl = ((y1 - y0) / 2, (x1 - x0) / 2) if axis == "x" else ((x1 - x0) / 2, (y1 - y0) / 2)

        def height(x, y):
            across, down = (abs(y - cy), abs(x - cx)) if axis == "x" else (abs(x - cx), abs(y - cy))
            d = across / hw
            if hip:
                d = max(d, (down - (hl - hw * hip)) / (hw * hip))
            return z0 + (ztop - z0) * max(0.0, 1 - d) ** curve

        if under:
            self.fill(x0 + eave, x1 - eave, y0 + eave, y1 - eave, z0, ztop + 1, under, lambda x, y, z: z <= height(x, y) - th)
        self.fill(x0, x1, y0, y1, z0, ztop + 1, mat, lambda x, y, z: height(x, y) - th < z <= height(x, y))

    def niche(self, face, c, at, hw, z0, h, deep, mat, pointed=True):
        """An arched recess in a wall facing +y ("y") or +x ("x"): c is its middle along the wall, at the wall's face."""
        for dz in range(h):
            t = (dz + 0.5) / h
            w = hw if t < 0.55 else hw * (1 - ((t - 0.55) / 0.45) ** 1.5 if pointed else math.sqrt(max(0.0, 1 - ((t - 0.55) / 0.45) ** 2)))
            if w < 0.5:
                continue
            for lo, hi, m in ((at - deep, at, 0), (at - deep - 1, at - deep, mat)):
                if face == "y":
                    self.box(c - w, c + w, lo, hi, z0 + dz, z0 + dz + 1, m)
                else:
                    self.box(lo, hi, c - w, c + w, z0 + dz, z0 + dz + 1, m)


def turn(vol, mats):
    return vol.turned(), {k: m.turned() for k, m in mats.items()}


SNOW = Mat("#dfe7f0")


def render(vol, mats, dither=0.45, amb=0.34, ground=True, scale=1.0, snow=0.0):
    """The model as pixels: rows of colours (None where empty), where its origin falls in them,
    the pixels that glow after dark with their material, and the ground pixels its shadow falls on.
    A scale above 1 draws every cube larger than a pixel. Snow from 0 to 1 settles on what faces up."""
    ox, oy, X, Y, Z, m = vol.ox, vol.oy, vol.X, vol.Y, vol.Z, vol.m
    umin, umax = ox - (oy + Y) - 3, ox + X - oy + 3 + int(Z * 0.6)
    vmin, vmax = math.floor((ox + oy) / 2 - Z) - 3, math.ceil((ox + X + oy + Y) / 2) + 3
    W, H, XY = math.ceil((umax - umin) * scale), math.ceil((vmax - vmin) * scale), X * Y
    tone_at = [[-1] * W for _ in range(H)]
    depth = [[-1e9] * W for _ in range(H)]
    who = [[0] * W for _ in range(H)]
    up = [[0.0] * W for _ in range(H)]
    shade = []
    lx, ly, lz = SUN
    # A ray runs along one diagonal of the cubes. The highest cube on each diagonal is where its ray starts,
    # and each cube darkens the ground where the sun's line through it comes down.
    first, cast, sx, sy = {}, set(), lx / lz, ly / lz
    for k in range(Z):
        for j in range(Y):
            row = m[X * j + XY * k:X * j + XY * k + X]
            if any(row):
                for i, val in enumerate(row):
                    if val:
                        first[(i - k, j - k)] = k
                        if ground:
                            cast.add((math.floor(i + 0.5 - sx * k), math.floor(j + 0.5 - sy * k)))
                            cast.add((math.floor(i + 0.5 - sx * (k + 1)), math.floor(j + 0.5 - sy * (k + 1))))

    def sunlit(px, py, pz):
        for s in range(1, 500):
            x, y, z = px + lx * s, py + ly * s, pz + lz * s
            i, j, k = math.floor(x - ox), math.floor(y - oy), math.floor(z)
            if k >= Z or i < 0 or j >= Y:
                return True
            if i < X and j >= 0 and m[i + X * j + XY * k]:
                return False
        return True

    probes = ((2, 0, 0), (-2, 0, 0), (0, 2, 0), (0, -2, 0), (0, 0, 2), (0, 0, -2),
              (3, 3, 0), (-3, 3, 0), (3, -3, 0), (0, 3, 3), (3, 0, 3), (0, -3, 3), (-3, 0, 3))
    for py in range(H):
        V = (py + 0.5) / scale + vmin
        for px in range(W):
            U = (px + 0.5) / scale + umin
            bx, by = (2 * V + U) / 2, (2 * V - U) / 2
            tlo, thi = max(ox - bx, oy - by, 0.0), min(ox + X - bx, oy + Y - by, float(Z))
            hit = i = j = k = 0
            a, b = math.floor(bx - ox), math.floor(by - oy)
            top = max(first.get((a, b), -1), first.get((a + 1, b), -1), first.get((a, b + 1), -1), first.get((a + 1, b + 1), -1))
            if top >= 0 and thi > tlo:
                t, fx, fy = thi - 0.25, bx - ox, by - oy
                if t > top + 1:
                    t -= 0.5 * math.ceil((t - top - 1) / 0.5)
                while t >= tlo:
                    i, j, k = int(fx + t), int(fy + t), int(t)
                    hit = m[i + X * j + XY * k]
                    if hit:
                        break
                    t -= 0.5
            if not hit:
                if (a, b) in cast:
                    shade.append((px, py))
                continue
            while True:
                # The face the ray came in through is the last of the cube's far sides it crossed.
                tx, ty, tz = i + 1 + ox - bx, j + 1 + oy - by, k + 1.0
                te = min(tx, ty, tz)
                # The steps are coarse, so the cube found may hide behind a nearer one: move to the nearer one.
                ni, nj, nk = i + (te == tx), j + (te == ty), k + (te == tz)
                if ni < X and nj < Y and nk < Z and m[ni + X * nj + XY * nk]:
                    i, j, k = ni, nj, nk
                    hit = m[i + X * j + XY * k]
                else:
                    break
            P, mat = (bx + te, by + te, te), mats[hit]
            if mat.flat:
                n = (1.0, 0.0, 0.0) if te == tx else (0.0, 1.0, 0.0) if te == ty else (0.0, 0.0, 1.0)
            else:
                gx = gy = gz = 0.0
                ci, cj, ck = math.floor(P[0] - ox), math.floor(P[1] - oy), math.floor(P[2] - 0.5)
                for dz in (-2, -1, 0, 1, 2):
                    if 0 <= ck + dz < Z:
                        for dy in (-2, -1, 0, 1, 2):
                            if 0 <= cj + dy < Y:
                                at = X * (cj + dy) + XY * (ck + dz)
                                for dx in (-2, -1, 0, 1, 2):
                                    if 0 <= ci + dx < X and m[ci + dx + at]:
                                        gx -= dx
                                        gy -= dy
                                        gz -= dz
                ln = math.sqrt(gx * gx + gy * gy + gz * gz) or 1.0
                n = (gx / ln, gy / ln, gz / ln)
            lam = n[0] * lx + n[1] * ly + n[2] * lz
            sun = 1.0 if lam > 0 and sunlit(P[0] + n[0] * 1.3, P[1] + n[1] * 1.3, P[2] + n[2] * 1.3) else 0.0
            # Corners and the foot of a wall are darker: count what crowds the space in front of the surface.
            qx, qy, qz = P[0] + n[0] * 1.6, P[1] + n[1] * 1.6, P[2] + n[2] * 1.6
            near = sum(1 for dx, dy, dz in probes if vol.at(qx + dx, qy + dy, qz + dz))
            ao = 1 - 0.5 * min(1.0, near / 7) - (0.2 * max(0.0, 1 - P[2] / 7) if abs(n[2]) < 0.5 else 0)
            level = ((amb + (1 - amb) * max(0.0, lam) * sun) * max(0.3, ao) + 0.1 * max(0.0, -lam)) * 6 - 0.2
            if mat.tex:
                level += mat.tex(P, n)
            if mat.glow is not None:
                level = mat.glow
            level += ((BAYER[py % 4][px % 4] + 0.5) / 16 - 0.5) * dither
            tone_at[py][px] = max(0, min(6, round(level)))
            depth[py][px], who[py][px], up[py][px] = te, hit, n[2]

    out, lit = [[None] * W for _ in range(H)], []
    around = ((0, 1), (1, 0), (-1, 0), (0, -1))
    for y in range(H):
        for x in range(W):
            if tone_at[y][x] < 0:
                # The outline takes the colour of what it borders, lighter where the light falls on the edge.
                for k, (dx, dy) in enumerate(around):
                    if 0 <= y + dy < H and 0 <= x + dx < W and tone_at[y + dy][x + dx] >= 0 and mats[who[y + dy][x + dx]].outline:
                        mat = mats[who[y + dy][x + dx]]
                        out[y][x] = mat.rim if k < 2 else mat.edge
                        break
                continue
            mat, level = mats[who[y][x]], tone_at[y][x]
            if mat.glow is not None:
                lit.append((x, y, who[y][x]))
            # A part standing well in front leaves a dark line; an open top or left edge catches the light.
            elif any(0 <= y + dy < H and 0 <= x + dx < W and depth[y + dy][x + dx] - depth[y][x] > 5 for dx, dy in around):
                level = 0
            elif (y == 0 or tone_at[y - 1][x] < 0 or x == 0 or tone_at[y][x - 1] < 0) and up[y][x] > -0.2:
                level = min(6, level + 1)
            if snow and mat.glow is None and up[y][x] > 0.92 - 0.45 * snow and hash3(x, y, 0, 61) < 0.55 + snow:
                out[y][x] = SNOW.ramp[min(6, level + 1)]
            else:
                out[y][x] = mat.ramp[level]
    return out, (round(-umin * scale), round(-vmin * scale)), lit, shade


# ---------- textures: how many tones lighter or darker a point on a surface is ----------

def along(P, n):
    return P[0] if abs(n[1]) > abs(n[0]) else P[1]


def courses(height, length, seed, joint=-1.2, band=None):
    """Walls laid in rows of blocks. A band names every how-manyth row is of paler stone."""
    def tex(P, n):
        if n[2] > 0.5:
            return (hash3(int(P[0] / 3), int(P[1] / 3), 0, seed) - 0.5) * 0.8
        s, z = along(P, n), P[2]
        row = math.floor(z / height)
        if band and row % band == band - 1:
            return 1.3
        s2 = s + (row % 2) * length / 2
        if z % height < 0.75 or s2 % length < 0.9:
            return joint
        return (hash3(math.floor(s2 / length), row, 0, seed) - 0.5) * 1.1
    return tex


def paving(size, seed):
    return lambda P, n: -0.9 if P[0] % size < 1 or P[1] % size < 1 else (hash3(int(P[0] / size), int(P[1] / size), 0, seed) - 0.5) * 0.7


def ribbed(cx, cy, ribs, deep=-1.2, rings=5):
    def tex(P, n):
        a = math.atan2(P[1] - cy, P[0] - cx)
        shine = max(0.0, n[0] * -0.5 + n[1] * 0.35 + n[2] * 0.8) ** 8 * 1.6
        return (deep if abs(math.sin(a * ribs / 2)) < 0.16 else 0.0) + (-0.5 if rings and P[2] % rings < 0.8 else 0.0) + shine
    return tex


def rings(every, seed):
    return lambda P, n: -1.0 if P[2] % every < 0.9 else (hash3(int(P[2] / 3), int(P[0] + P[1]), 0, seed) - 0.5) * 0.5


def tiles(P, n):
    """Glazed tilework: a lattice of pale lines over deep blue."""
    s, z = along(P, n), P[2]
    return 1.1 if (s + z) % 6 < 1 or (s - z) % 6 < 1 else (hash3(int((s + z) / 6), int((s - z) / 6), 0, 9) - 0.5) * 0.6


def shingles(P, n):
    z = P[2]
    row = math.floor(z / 2)
    s = P[0] + P[1] * 0.37 + (row % 2) * 2
    return -1.2 if z % 2 < 0.6 else -0.7 if s % 4 < 0.8 else (hash3(int(s / 4), row, 0, 12) - 0.5) * 0.8


def gleam(P, n):
    return max(0.0, n[0] * -0.3 + n[1] * 0.5 + n[2] * 0.8) ** 5 * 2.0
