"""Road-level elevations of the atlas voxel models, with a separate lamp plane.

The camera looks towards -Y, tilted a few degrees down to show the roofs. Each pixel is supersampled:
its ray finds the first cube, which is lit by the sun with cast shadows, shaded in corners and hazed
with distance, then the picture is reduced to the sprite's size.
All sprites share a baseline. No ground tile, cast shadow or atlas border.
"""
import json
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, minimum_filter

import landmarks
import landmarks_new
from hd import SNOW
from places import PLACES
from scene_build import SITE_OF

OUT = Path(__file__).resolve().parents[1] / "art" / "ride"
MODELS = {**landmarks.MODELS, **landmarks_new.MODELS}
SS = 3
# x right, y towards the camera, z up. Low morning sun from the left, in front of the road.
SUN = np.array([-.64, .42, .64]) / np.linalg.norm([-.64, .42, .64])
HAZE = np.array([181, 193, 206])
LAMP = (255, 202, 106)


def elevation(vol, materials, key):
    """Base, winter and lamp images at SS pixels per cube."""
    cells = np.frombuffer(vol.m, np.uint8).reshape(vol.Z, vol.Y, vol.X)
    Z, Y, X = cells.shape
    yaw = 0 if key == "bisotun" else .19
    pitch = 0 if key == "bisotun" else .085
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


# Landmarks cut into a cliff or standing on rock: over what share of the picture the rock comes down to the ground at its
# left and right, and how deep its skyline is broken.
CRAGS = {"kucha": (.13, .17, 0), "leshan": (.24, .26, 0), "petra": (.2, .24, 0), "trebizond": (.2, .24, .05), "luoyang": (.15, .2, 0),
         "bamiyan": (.1, .12, 0), "tashrabat": (.3, .34, .3), "luding": (.1, .1, 0), "dujiangyan": (.1, 0, 0)}


def crag(images, key):
    """Weathers the sides of a voxel cliff into broken slopes, where the model's own bounds would cut it off straight."""
    left, right, broken = CRAGS[key]
    x0, y0, x1, y1 = Image.fromarray(images[0]).getbbox()
    cols, rows = -(-(x1-x0)//SS), (y1-y0)//SS
    rng = np.random.default_rng(sum(map(ord, key)))
    at = (np.arange(cols)+.5)/cols
    rough = sum(w*np.interp(np.arange(cols), np.arange(0, cols+p, p), rng.uniform(-1, 1, len(np.arange(0, cols+p, p))))
                for p, w in ((13, .5), (5, .3), (2, .2)))
    rise = np.ones(cols)
    for share, d in ((left, at), (right, 1-at)):
        if share:
            t = np.clip(d/share, 0, 1)
            # Steep faces between ledges, as rock breaks.
            slope = .55*t + .45*(np.floor(t*4) + np.clip((t*4 % 1)*2.5, 0, 1))/4
            rise = np.minimum(rise, np.where(t < 1, slope + rough*.13*np.sin(np.pi*t), 1))
    rise -= broken*(.5 + .5*rough)*np.sin(np.pi*at)**.3 if broken else 0
    top = np.repeat(np.round(rows*(1-np.clip(rise, 0, 1))), SS)[:x1-x0]*SS
    out = []
    for image in images:
        image = image.copy()
        part = image[y0:y1, x0:x1]
        had = part[..., 3].argmax(0)
        yy = np.arange(y1-y0)[:, None]
        cut = top > had
        part[yy < top] = 0
        # The new faces: the sun catches those on the left, those on the right lie in shade.
        below = (yy - top)/SS
        part[..., :3] = np.where((cut & (below >= 0))[..., None], (part[..., :3]*np.where(
            np.arange(x1-x0) < (x1-x0)/2, 1 + .22*np.clip(1-below/2, 0, 1), .74 + .26*np.clip(below/9, 0, 1))[..., None]).clip(0, 255),
            part[..., :3])
        out.append(image)
    return out


def cliff(relief, winter=False):
    """Continue the inscription's rock into the hillside instead of cutting it at the voxel bounds."""
    rng = np.random.default_rng(515)
    height, width = 128, 368
    y, x = np.mgrid[:height, :width]
    # Broken limestone ridge, broad talus apron and slanting beds.
    roof = np.interp(x, [0,39,75,97,128,165,190,224,266,280,311,367],
                     [122,96,81,48,38,12,22,17,50,73,87,123])
    roof += np.interp(x, np.arange(0,width,4), rng.uniform(-5,5,len(range(0,width,4))))
    crags = np.zeros_like(roof)
    for period, weight in [(27,1), (12,.52), (5,.32), (2,.16)]:
        u = x + y*.26 + 2*np.sin(y*.19)
        crags += weight*np.interp(u, np.arange(0, width+64, period),
                                  rng.normal(size=len(range(0,width+64,period))))
    beds = y + .17*x + 3*np.sin(x*.06)
    value = 2.8 + crags + 5*np.gradient(crags,axis=1) + .32*np.sin(beds*.55)
    value += rng.normal(0,.27,x.shape) - (beds%11 < 1)*.52
    value += np.clip((roof+5-y)*.34,0,1.3)
    palette = np.array([[82,70,78],[112,91,89],[138,111,97],[162,134,111],
                        [179,152,125],[201,175,144],[227,202,166]], np.uint8)
    pixels = np.zeros((height,width,4),np.uint8)
    pixels[:,:,:3] = palette[value.round().astype(int).clip(0,6)]
    if winter:
        pixels[y < roof + 3 + np.maximum(crags, 0)*6, :3] = (224, 222, 209)
    pixels[:,:,3] = (y >= roof)*255
    # Preserve the king, procession and cuneiform panels from the original front face.
    panel = relief[26:61,30:86,:3].astype(float).mean(axis=2)
    # Retain carved edges while letting the natural bedding run through the relief.
    carving = (panel - gaussian_filter(panel, 3))*1.65 + (panel-170)*.26
    rock = pixels[48:83,149:205,:3].astype(float)
    pixels[48:83,149:205,:3] = np.clip(rock*.56 + np.array([166,139,112])*.44
                                        + carving[:,:,None], 0, 255)
    return Image.fromarray(pixels)


# Landmarks modelled in Blender by tools/ride_towns.py, whose pictures stay as they are.
MODELLED = {"samarkand"}


def build(keys=None):
    OUT.mkdir(exist_ok=True)
    lit, heights = [], {}
    for key in keys or MODELS:
        if key in MODELLED:
            near = Image.open(OUT/f"site-{key}-near.png")
            lit.append(key)
            heights[key] = round(1 - near.getbbox()[1]/near.height, 2)
            continue
        base, winter, lamps = elevation(*MODELS[key]()[:2], key)
        if key == "bisotun":
            # The cliff samples the relief at one pixel per cube.
            h, w = base.shape[0]//SS, base.shape[1]//SS
            relief = np.asarray(Image.fromarray(base).resize((w, h), Image.Resampling.BOX))
            cliff(relief).save(OUT/"site-bisotun.png")
            cliff(relief, True).save(OUT/"site-bisotun-snow.png")
            continue
        if key in CRAGS:
            base, winter, lamps = crag((base, winter, lamps), key)
        if lamps.any():
            lit.append(key)
        else:
            (OUT/f"site-{key}-lit.png").unlink(missing_ok=True)
        bbox = Image.fromarray(base).getbbox()
        # A town's landmark is seen up close from its streets, so it also comes at twice the size.
        walled = PLACES[SITE_OF.get(key, key)][3] in ("city", "town", "port")
        for suffix, data in [("",base), ("-snow",winter), ("-lit",lamps)]:
            if suffix == "-lit" and not lamps.any():
                continue
            for scale, near in [(1, ""), (2, "-near")][:1 + walled]:
                obj = Image.fromarray(data).crop(bbox)
                ratio = min(188*scale/obj.width, 94*scale/obj.height)
                obj = obj.resize((round(obj.width*ratio),round(obj.height*ratio)), Image.Resampling.LANCZOS)
                canvas = Image.new("RGBA", (192*scale,96*scale))
                canvas.paste(obj, ((192*scale-obj.width)//2,96*scale-obj.height))
                canvas.save(OUT/f"site-{key}{near}{suffix}.png", optimize=True)
                if near:
                    heights[key] = round(obj.height/canvas.height, 2)

    if not keys:
        # Some windows face away from the roadside camera.
        (OUT.parents[1]/"ride-sites.js").write_text(
            "// Generated by tools/ride_landmarks.py\nexport const LIT_SITES = new Set("
            + json.dumps(sorted(lit), indent=2) + ");\n"
            "// How much of its picture's height each town's landmark fills.\nexport const SITE_HEIGHT = "
            + json.dumps(dict(sorted(heights.items())), indent=2) + ";\n")


if __name__ == "__main__":
    import sys
    build(sys.argv[1:])
