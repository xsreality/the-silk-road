"""The view from the road of a model made of cubes, such as the relay tower of beacon.py, for ride_signals.py.

The camera looks towards -Y, tilted a few degrees down to show the roofs. Each pixel is supersampled:
its ray finds the first cube, which is lit by the sun with cast shadows, shaded in corners and hazed
with distance. There is no ground tile, cast shadow or atlas border."""

import numpy as np
from scipy.ndimage import gaussian_filter, minimum_filter

from hd import SNOW

SS = 3
# x right, y towards the camera, z up. Low morning sun from the left, in front of the road.
SUN = np.array([-.64, .42, .64]) / np.linalg.norm([-.64, .42, .64])
HAZE = np.array([181, 193, 206])
LAMP = (255, 202, 106)


def elevation(vol, materials):
    """Base, winter and lamp images at SS pixels per cube."""
    cells = np.frombuffer(vol.m, np.uint8).reshape(vol.Z, vol.Y, vol.X)
    Z, Y, X = cells.shape
    yaw = .19
    pitch = .085
    H, W = Z + int(Y*pitch), X + int(Y*yaw)
    sv, su = [a.ravel() for a in np.meshgrid((np.arange(H*SS)+.5)/SS, (np.arange(W*SS)+.5)/SS, indexing="ij")]
    n_px = sv.size
    hit = np.zeros(n_px, np.uint8)
    cell = np.zeros((n_px, 3), int)
    live = np.arange(n_px)
    for t in np.arange(.125, Y, .25):
        x, z = su[live] - t*yaw, Z - sv[live] + (Y-t)*pitch
        i, j, k = np.floor(x).astype(int), int(Y-t), np.floor(z).astype(int)
        inside = (i >= 0) & (i < X) & (k >= 0) & (k < Z)
        m = np.zeros(live.size, np.uint8)
        m[inside] = cells[k[inside], j, i[inside]]
        got = m > 0
        hit[live[got]] = m[got]
        cell[live[got]] = np.stack([i[got], np.full(got.sum(), j), k[got]], 1)
        live = live[~got]
        if not live.size:
            break
    # Ignore the paving and grass beneath the buildings.
    hit[sv >= H - (2 + int(Y*pitch))] = 0
    seen = np.nonzero(hit)[0]
    i, j, k = cell[seen].T
    s_u, s_v = su[seen], sv[seen]
    # The face the ray came in through is the cube side it crossed last.
    entry = np.stack([(s_u-(i+1))/yaw if yaw else np.full(seen.size, -np.inf), Y-(j+1.),
                      Y-(k+1-Z+s_v)/pitch if pitch else np.full(seen.size, -np.inf)], 1)
    face = entry.argmax(1)
    te = np.maximum(entry.max(1), 0)
    P = np.stack([s_u - te*yaw, Y - te, Z - s_v + (Y-te)*pitch], 1)
    normal = np.eye(3)[face]
    occupied = (cells > 0).astype(float)
    smooth = gaussian_filter(occupied, 1.2)
    gk, gj, gi = np.gradient(smooth)
    rounded = np.array([not materials[h].flat for h in hit[seen]])
    if rounded.any():
        g = -np.stack([gi[k, j, i], gj[k, j, i], gk[k, j, i]], 1)[rounded]
        length = np.linalg.norm(g, axis=1, keepdims=True)
        g = np.where(length > 1e-3, g/np.maximum(length, 1e-6), normal[rounded])
        view = np.array([yaw, 1, pitch]) / np.linalg.norm([yaw, 1, pitch])
        g = np.where((g @ view)[:, None] > .05, g, normal[rounded])
        normal[rounded] = g

    lam = normal @ SUN
    sunlit = lam > 0
    q = P + normal*.6
    live = np.nonzero(sunlit)[0]
    for step in range(1, 600):
        r = q[live] + SUN*step*.6
        i2, j2, k2 = np.floor(r).T.astype(int)
        out = (i2 < 0) | (i2 >= X) | (j2 >= Y) | (j2 < 0) | (k2 >= Z) | (k2 < 0)
        blocked = np.zeros(live.size, bool)
        ok = ~out
        blocked[ok] = cells[k2[ok], j2[ok], i2[ok]] > 0
        sunlit[live[blocked]] = False
        live = live[~(blocked | out)]
        if not live.size:
            break
    crowd = gaussian_filter(occupied, 1.6)
    a = np.clip(np.floor(P + normal*1.8).astype(int), 0, [X-1, Y-1, Z-1])
    ao = np.clip(1 - crowd[a[:, 2], a[:, 1], a[:, 0]], .45, 1)
    ao -= .18*np.clip(1 - P[:, 2]/7, 0, 1)*(np.abs(normal[:, 2]) < .5)
    sky = .3 + .12*normal[:, 2]
    level = ((sky + (1-sky)*np.maximum(lam, 0)*np.where(sunlit, 1, .45))*ao + .1*np.maximum(-lam, 0))*6 - .25
    world = P + [vol.ox, vol.oy, 0]
    glow = np.zeros(seen.size, bool)
    for m_id in np.unique(hit[seen]):
        mat = materials[m_id]
        idx = np.nonzero(hit[seen] == m_id)[0]
        if mat.glow is not None:
            level[idx] = mat.glow
            glow[idx] = True
        elif mat.tex:
            for n in idx:
                level[n] += mat.tex(tuple(world[n]), tuple(normal[n]))
    level = np.clip(level, 0, 6)

    def paint(ramps, level):
        lo = np.floor(level).astype(int).clip(0, 5)
        f = (level - lo)[:, None]
        rows = np.arange(len(level))
        return ramps[rows, lo]*(1-f) + ramps[rows, lo+1]*f

    ramps = np.zeros((seen.size, 7, 3))
    for m_id in np.unique(hit[seen]):
        ramps[hit[seen] == m_id] = [list(bytes.fromhex(c[1:])) for c in materials[m_id].ramp]
    rgb = paint(ramps, level)
    snow_ramp = np.broadcast_to(np.array([list(bytes.fromhex(c[1:])) for c in SNOW.ramp], float), ramps.shape)
    snow_rgb = paint(snow_ramp, np.clip(level+.8, 0, 6))
    snowy = (normal[:, 2] > .45) & ~glow
    haze = (.1 + .12*te/Y)[:, None]
    # A part standing well in front leaves a soft dark line on what lies behind it.
    depth = np.full(H*SS*W*SS, np.inf)
    depth[seen] = te
    nearer = minimum_filter(depth.reshape(H*SS, W*SS), SS+1).ravel()[seen]
    rim = np.where(te - nearer > 4, .78, 1)[:, None]

    def image(colors):
        px = np.zeros((H*SS*W*SS, 4))
        px[seen, :3] = colors*rim*(1-haze) + HAZE*haze
        px[seen, 3] = 255
        return px.reshape(H*SS, W*SS, 4).round().astype(np.uint8)

    winter = rgb.copy()
    winter[snowy] = snow_rgb[snowy]
    lamps = np.zeros((H*SS*W*SS, 4))
    lamps[seen[glow]] = (*LAMP, 255)
    return image(rgb), image(winter), lamps.reshape(H*SS, W*SS, 4).astype(np.uint8)
