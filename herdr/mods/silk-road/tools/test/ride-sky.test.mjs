import { test } from "node:test";
import assert from "node:assert/strict";
import { existsSync } from "node:fs";
import { walk } from "./scene.mjs";
import { landscape, rideAlong } from "../../ride.js";
import { weatherAt } from "../../ride-sky.js";
import { routeFor } from "../../journey.js";
import { EDGES } from "../../scene.js";

const MIN = 60000, HOUR = 3600000, T0 = Date.UTC(2026, 0, 1);
const SEASONS = ["spring", "summer", "autumn", "winter"];
const MINE = /\/(sky-fx-|wx-)/, VEILS = new Set(["#262c3c", "#c4925a", "#e4e6ec", "#c8d6ff"]);
const art = new URL("../../../../", import.meta.url);

// The fields of a Ride Along scene that the weather reads; the hour turns with the clock.
const where = (path, d, season) => ({ trip: { path, d }, season });
function weather({ trip, season }, now, rise = 6.5) {
  const here = landscape(trip, season), route = routeFor(trip);
  const sky = { hour: (now / HOUR + 5) % 24, rise };
  return weatherAt({ trip, route, season, here, sky, now, km: trip.d * route.km, distance: here.distance, sea: here.biome === "sea" });
}
const sample = (place, n, step = 47*MIN) => Array.from({ length: n }, (_, i) => weather(place, T0 + i*step));
const share = (list, kinds) => list.filter((w) => kinds.includes(w.kind) && w.amount > .1).length / list.length;

const crew = ["ana", "bo", "cy"].map((address) => ({ address, name: address, kind: "camel", role: "scout", status: "working", since: 0 }));
function ride({ trip, season }, now, { hour = 12, night = 0, still = false, working = true, moon = 4, height = 390 } = {}) {
  const party = { name: "atlas", stage: working ? "moving" : "settled", working: working ? 3 : 0,
    members: crew.map((m) => working ? m : { ...m, role: "resting", status: "idle" }) };
  return rideAlong({ trip, season, agent: { address: "ana", status: working ? "working" : "idle" }, name: "ana", kind: "camel",
    sky: { hour, rise: 6.5, set: 18.5, night, dawn: 0, dusk: 0, moon, moonlight: moon ? .5 : 0 }, width: 1584, height,
    elapsed: 2600, now, still, party });
}
const mine = (tree) => [...walk(tree)].filter((el) => el.src && MINE.test(el.src) || el.kind === "div" && VEILS.has(el.style.bg))
  .map((el) => JSON.stringify([el.src, el.style]));

const INDIA = where(["varanasi", "pataliputra"], .5, "summer"), PAMIR = where(["tashkurgan", "khunjerab"], .5, "winter");
const DUNES = where(["dunhuang", "yumen"], .5, "spring"), STEPPE = where(["tus", "nishapur"], .5, "summer");
const SEA = (season) => where(["trebizond", "constantinople"], .4, season);

test("the weather is the same for the same place and moment", () => {
  for (const place of [INDIA, PAMIR, DUNES, SEA("winter")]) for (let i = 0; i < 20; i++) {
    const now = T0 + i*97*MIN;
    assert.deepEqual(weather(place, now), weather(place, now));
  }
  assert.deepEqual(mine(ride(STEPPE, T0 + 5*HOUR)), mine(ride(STEPPE, T0 + 5*HOUR)));
});

test("the weather changes over the days and from one land to another", () => {
  for (const place of [INDIA, PAMIR, DUNES, STEPPE]) assert.ok(new Set(sample(place, 300).map((w) => w.kind)).size >= 3);
  const a = sample(INDIA, 300), b = sample(DUNES, 300);
  assert.ok(a.filter((w, i) => w.kind !== b[i].kind).length > 60);
});

test("each land gets the weather that fits it", () => {
  assert.ok(share(sample(PAMIR, 600), ["snow"]) > .05, "snow in the Pamir in winter");
  assert.equal(share(sample(PAMIR, 600), ["sand", "rain"]), 0);
  assert.ok(share(sample(INDIA, 600), ["rain", "storm"]) > .3, "the monsoon in an Indian summer");
  assert.ok(share(sample(DUNES, 600), ["sand"]) > .05, "sandstorms over the dunes in spring");
  for (const season of SEASONS) {
    const sea = sample(SEA(season), 400);
    assert.equal(share(sea, ["rain", "sand", "snow"]), 0, `nothing falls at sea in ${season}`);
  }
});

test("clear weather holds most of the time over a year of roads", () => {
  const all = [];
  for (let i = 0; i < 4000; i++) {
    const e = EDGES[(i*13) % EDGES.length];
    all.push(weather(where([e.a, e.b], (i*.0137) % 1, SEASONS[Math.floor(i/5) % 4]), T0 + i*97*MIN));
  }
  const clear = all.filter((w) => w.kind === "clear" || w.amount < .15).length / all.length;
  assert.ok(clear > .5, `clear ${clear}`);
  assert.ok(share(all, ["rain", "storm", "snow", "sand", "mist"]) < .3);
});

test("the weather eases from minute to minute, one kind fading out before the next comes in", () => {
  for (const place of [INDIA, DUNES, STEPPE]) {
    let was = weather(place, T0);
    for (let i = 1; i < 6*24*60; i++) {
      const w = weather(place, T0 + i*MIN);
      if (w.kind === was.kind) assert.ok(Math.abs(w.amount - was.amount) < .3, `${w.amount} after ${was.amount}`);
      else assert.ok(w.amount < .3 && was.amount < .3, `${was.kind} ${was.amount} to ${w.kind} ${w.amount}`);
      assert.ok(Math.abs(w.wind - was.wind) < .3);
      was = w;
    }
  }
});

test("a still view of the weather holds still: no moving rain, flashes or shooting stars", () => {
  const found = (place, kind) => {
    for (let i = 0; i < 4000; i++) {
      const now = T0 + i*23*MIN;
      const w = weather(place, now);
      if (w.kind === kind && (kind === "clear" || w.amount > .5) && JSON.stringify(w) === JSON.stringify(weather(place, now + 7000))) return now;
    }
    assert.fail(`no ${kind}`);
  };
  for (const [place, kind, opts] of [[STEPPE, "storm", { hour: 18 }], [INDIA, "rain", {}], [PAMIR, "snow", {}],
    [DUNES, "sand", {}], [STEPPE, "clear", { hour: 23, night: 1 }]]) {
    const now = found(place, kind);
    for (const dt of [1200, 3300, 7000]) assert.deepEqual(mine(ride(place, now, { ...opts, still: true })),
      mine(ride(place, now + dt, { ...opts, still: true })), `${kind} after ${dt} ms`);
  }
});

test("a storm flashes now and then while the party rides, briefly", () => {
  let flashes = 0, bolts = 0, frames = 0;
  for (let i = 0; i < 3000 && frames < 1500; i++) {
    const now = T0 + i*29*MIN;
    if (weather(STEPPE, now).kind !== "storm" || weather(STEPPE, now).amount < .6) continue;
    for (let f = 0; f < 50; f++, frames++) {
      const els = [...walk(ride(STEPPE, now + f*160, { hour: 18 }))];
      flashes += els.some((el) => el.style.bg === "#c8d6ff");
      bolts += els.some((el) => /wx-bolt/.test(el.src ?? ""));
    }
  }
  assert.ok(frames >= 500, `frames ${frames}`);
  assert.ok(flashes > 0 && flashes / frames < .05, `flashes ${flashes} of ${frames}`);
  assert.ok(bolts >= flashes && bolts / frames < .1, `bolts ${bolts} of ${frames}`);
});

test("a clear dry day adds little, and no frame adds more than a couple of dozen elements", () => {
  for (let i = 0; i < 400; i++) {
    const now = T0 + i*61*MIN;
    const w = weather(STEPPE, now);
    if (w.kind !== "clear") continue;
    assert.ok(mine(ride(STEPPE, now, { hour: 13 })).length <= 3);
    break;
  }
  for (let i = 0; i < 600; i++) {
    const e = EDGES[(i*7) % EDGES.length], hour = (i*5.3) % 24, night = hour < 5.5 || hour > 19.5 ? 1 : 0;
    const tree = ride(where([e.a, e.b], (i*.137) % 1, SEASONS[i % 4]), T0 + i*3.7*HOUR, { hour, night, moon: i % 8 });
    assert.ok(mine(tree).length <= 25, `${e.a}>${e.b}`);
  }
});

test("the moon stands behind the ridges, which carry the night themselves", () => {
  for (const hour of [19, 21, 23, 2]) {
    const order = [...walk(ride(STEPPE, T0, { hour, night: 1 }))].map((el) => el.src ?? el.style?.bg ?? "");
    const moon = order.findLastIndex((s) => s.includes("sky-fx-moon-")), ridge = order.findIndex((s) => /ride\/ridge-/.test(s));
    assert.equal(order.filter((s) => s.includes("sky-fx-moon-")).length, 2, `lit again over the night at ${hour}`);
    assert.ok(moon < ridge, `behind the ridges at ${hour}`);
    assert.match(order[ridge + 1], /ride\/shade\/ridge-/);
  }
});

test("a picture's outermost half pixel is cut off at any height of the band", () => {
  const boxes = (el) => typeof el !== "object" || !el ? [] : [...el.kids?.[0]?.src?.includes("sky-fx-moon-") ? [el] : [], ...(el.kids ?? []).flatMap(boxes)];
  for (let height = 240; height < 420; height += 7) for (const hour of [19.4, 20.8, 22.1]) {
    const cut = boxes(ride(STEPPE, T0, { hour, night: 1, height }));
    assert.equal(cut.length, 2);
    for (const { style: s, kids: [{ style: k }] } of cut) for (const by of [-k.left, -k.top, k.left + k.w - s.w, k.top + k.h - s.h])
      assert.ok(by >= height/180/2, `${by} at ${height}`);
  }
});

test("every picture the sky and weather draw exists", () => {
  const files = new Set();
  const scenes = [[INDIA, {}], [PAMIR, {}], [DUNES, {}], [STEPPE, { hour: 18 }], [SEA("winter"), {}],
    [where(["dunhuang", "yumen"], .5, "summer"), { hour: 13 }], [where(["naryn", "suyab"], .5, "summer"), { hour: 23, night: 1 }]];
  for (const [place, opts] of scenes) for (let i = 0; i < 160; i++)
    for (const el of walk(ride(place, T0 + i*41*MIN + (i % 7)*1000, { ...opts, moon: i % 8, night: opts.night ?? (i % 3 ? 0 : 1) })))
      if (el.src && MINE.test(el.src)) files.add(el.src);
  for (const name of ["sky-fx-moon-1", "sky-fx-moon-4", "sky-fx-moon-7", "sky-fx-stars", "sky-fx-milkyway", "sky-fx-clouds",
    "sky-fx-overcast", "sky-fx-haze", "sky-fx-dust", "wx-rain-0", "wx-rain-4", "wx-snow", "wx-sand", "wx-mist", "wx-shimmer-0",
    "wx-shimmer-1", "wx-bolt-0", "wx-bolt-1", "wx-meteor", "wx-shadow-0", "wx-shadow-2", "wx-campfire-0", "wx-campfire-1"])
    files.add(`mods/silk-road/art/ride/${name}.png`);
  for (const src of files) assert.ok(existsSync(new URL(src, art)), src);
  assert.ok([...files].some((f) => f.includes("wx-campfire")), "campfires at night in open country");
});

test("riding through any weather leaves the trip as it was", () => {
  for (const place of [INDIA, PAMIR, DUNES, STEPPE, SEA("autumn")]) {
    const trip = structuredClone(place.trip), before = JSON.stringify(trip);
    for (let i = 0; i < 30; i++) ride({ trip, season: place.season }, T0 + i*53*MIN, { hour: i % 24, night: i % 2 });
    assert.equal(JSON.stringify(trip), before);
  }
});
