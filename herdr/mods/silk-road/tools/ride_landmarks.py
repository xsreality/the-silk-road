"""Road-level elevations of the atlas voxel models, with a separate lamp plane.

The camera looks towards -Y, tilted a few degrees down to show the roofs.
All sprites share a baseline. No ground tile, cast shadow or atlas border.
"""
import json
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, maximum_filter

import landmarks
import landmarks_new

OUT = Path(__file__).resolve().parents[1] / "art" / "ride"
MODELS = {**landmarks.MODELS, **landmarks_new.MODELS}


def elevation(vol, materials, key):
    # Project parallel rays with modest yaw. Scan back to front so the nearest
    # occupied cell supplies both the material and the depth used for lighting.
    cells = np.frombuffer(vol.m, np.uint8).reshape(vol.Z, vol.Y, vol.X)
    yaw = 0 if key == "bisotun" else .19
    pitch = 0 if key == "bisotun" else .085
    shape = (vol.Z + int(vol.Y*pitch), vol.X + int(vol.Y*yaw))
    ids = np.zeros(shape, np.uint8)
    depth = np.zeros(shape, float)
    for j in range(vol.Y):
        z, x = np.nonzero(cells[:, j, :])
        y = vol.Z-1-z + int(j*pitch)
        u = x + int((vol.Y-1-j)*yaw)
        ids[y, u] = cells[z, j, x]
        depth[y, u] = j+1
    # Ignore the paving and grass beneath the buildings.
    ids[-(2 + int(vol.Y*pitch)):] = 0
    mask = ids > 0
    depth[~mask] = 0
    sy, sx = np.gradient(gaussian_filter(depth, .85))
    lambert = (.68 + .59*sx + .63*sy) / np.sqrt(1 + sx*sx + sy*sy)
    occlusion = np.clip((maximum_filter(depth, 5)-depth)/10, 0, 1)
    tone = 1.55 + lambert*2.7 - .9*occlusion
    snow = (sy > .55) & (sy > abs(sx))
    rgba = np.zeros((*shape, 4), np.uint8)
    lamps = np.zeros_like(rgba)
    for i in np.unique(ids[mask]):
        mat = materials[i]
        yy, xx = np.where(ids == i)
        light = tone[yy, xx]
        if mat.tex:
            for n, (y, x) in enumerate(zip(yy, xx)):
                j = int(depth[y, x])-1
                pos = (float(x-int((vol.Y-1-j)*yaw)+vol.ox)+.5, j+vol.oy+1., float(vol.Z-y+int(j*pitch))-.5)
                light[n] += mat.tex(pos, (0., 1., 0.))
        if mat.glow is not None:
            lamps[yy, xx] = (255, 202, 106, 255)
            light[:] = mat.glow
        palette = np.array([list(bytes.fromhex(c[1:])) for c in mat.ramp])
        rgb = palette[np.rint(light).astype(int).clip(0, 6)]
        rgba[yy, xx, :3] = rgb*.84 + np.array([176, 154, 134])*.16
        rgba[yy, xx, 3] = 255
    winter = rgba.copy()
    winter[snow & mask, :3] = (224, 222, 209)
    return rgba, winter, lamps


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


def build(keys=None):
    OUT.mkdir(exist_ok=True)
    lit = []
    for key in keys or MODELS:
        base, winter, lamps = elevation(*MODELS[key]()[:2], key)
        if key == "bisotun":
            cliff(base).save(OUT/"site-bisotun.png")
            cliff(base, True).save(OUT/"site-bisotun-snow.png")
            continue
        if lamps.any():
            lit.append(key)
        bbox = Image.fromarray(base).getbbox()
        for suffix, data in [("",base), ("-snow",winter), ("-lit",lamps)]:
            if suffix == "-lit" and not lamps.any():
                continue
            obj = Image.fromarray(data).crop(bbox)
            ratio = min(188/obj.width, 94/obj.height)
            obj = obj.resize((round(obj.width*ratio),round(obj.height*ratio)), Image.Resampling.NEAREST)
            canvas = Image.new("RGBA", (192,96))
            canvas.paste(obj, ((192-obj.width)//2,96-obj.height))
            canvas.save(OUT/f"site-{key}{suffix}.png")

    if not keys:
        # Some windows face away from the roadside camera.
        (OUT.parents[1]/"ride-sites.js").write_text(
            "// Generated by tools/ride_landmarks.py\nexport const LIT_SITES = new Set("
            + json.dumps(sorted(lit), indent=2) + ");\n")


if __name__ == "__main__":
    import sys
    build(sys.argv[1:])
