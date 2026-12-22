import { test } from "node:test";
import assert from "node:assert/strict";
import { readdirSync, statSync } from "node:fs";
import { FAMOUS_ART } from "../../ride-famous-art.js";
import { FAMOUS } from "../../famous.js";
import { hasArt } from "./scene.mjs";

const mod = new URL("../../", import.meta.url);
// A camel's longer stride is drawn in 14 frames, as the party's camels are; everyone else walks in 12.
const CAMELS = new Set(["silkprincess", "miwnay", "duhuan", "marcopolo"]);
const png = (name) => `art/ride/${name}.png`;
const both = (name) => [name, `${name}-l`];

// Every file name the module promises, for a traveller and each companion.
const files = (key, a) => {
  const out = [];
  for (let f = 0; f < a.poses.walk; f++) out.push(...both(`famous-${key}-${f}`));
  out.push(...both(`famous-${key}-still`), ...both(`famous-${key}-glance`));
  for (const pose of ["greet", "farewell", "sit"]) for (let f = 0; f < a.poses[pose]; f++) out.push(...both(`famous-${key}-${pose}-${f}`));
  if (a.mounted) out.push(...both(`famous-${key}-mount`));
  for (const c of a.companions) {
    for (let f = 0; f < (c.frames ?? 12); f++) out.push(...both(`famous-${key}-${c.id}-${f}`));
    out.push(...both(`famous-${key}-${c.id}-still`));
    for (let f = 0; f < 2; f++) out.push(...both(`famous-${key}-${c.id}-sit-${f}`));
  }
  return out;
};

test("every famous traveller has art", () => {
  assert.deepEqual(Object.keys(FAMOUS_ART).sort(), FAMOUS.map((f) => f.key).sort());
});

test("every picture the module names exists, facing both ways", () => {
  for (const [key, a] of Object.entries(FAMOUS_ART))
    for (const name of files(key, a)) assert.ok(hasArt(png(name)), name);
});

test("pose counts are the ones Ride Along plays", () => {
  for (const [key, a] of Object.entries(FAMOUS_ART)) {
    const frames = CAMELS.has(key) ? 14 : 12;
    assert.equal(a.frames ?? 12, frames, `${key} walks in ${frames} frames`);
    assert.deepEqual({ ...a.poses, mount: undefined }, { walk: frames, greet: 4, farewell: 2, glance: 1, sit: 2, mount: undefined }, key);
    assert.equal(a.poses.mount === 1, a.mounted, key);
    assert.ok(!hasArt(png(`famous-${key}-${a.poses.walk}`)), `${key} has no walk frame past its last`);
  }
});

test("sizes and points are sane", () => {
  const inside = (box, [x, y], what) => assert.ok(x >= 0 && x <= box.w && y >= 0 && y <= box.h, what);
  for (const [key, a] of Object.entries(FAMOUS_ART)) {
    assert.ok(a.h > (a.mounted ? 55 : 35) && a.h < 140 && a.w > 15 && a.w < 140, `${key} size ${a.w}x${a.h}`);
    assert.ok(a.ox > 0 && a.ox < a.w && Math.abs(a.oy - a.h) < 1.5, `${key} stands inside its picture`);
    inside(a, a.head, `${key} head`);
    inside(a, a.top, `${key} top`);
    assert.ok(a.top[1] < a.h / 2, `${key} top is above the middle`);
    assert.ok(a.stride > 15 && a.stride < 60, `${key} stride ${a.stride}`);
    for (const box of [a.sit, ...(a.mounted ? [a.mount] : [])])
      assert.ok(box.w > 5 && box.h > 5 && box.ox >= 0 && box.ox <= box.w && box.oy <= box.h, key);
    for (const c of a.companions) {
      assert.ok(c.name && c.w > 5 && c.h > 5 && c.stride > 5 && Number.isFinite(c.offset), `${key} ${c.id}`);
      inside(c, c.top, `${key} ${c.id} top`);
    }
  }
});

test("the famous art stays small", () => {
  let bytes = 0;
  for (const dir of ["art/ride/", "art/ride/strip/"]) for (const f of readdirSync(new URL(dir, mod)))
    if (f.startsWith("famous-")) bytes += statSync(new URL(dir + f, mod)).size;
  assert.ok(bytes < 4.5e6, `${(bytes / 1e6).toFixed(2)} MB`);
});
