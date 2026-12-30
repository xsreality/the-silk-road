import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { host } from "herdr";
import { stage, walk, Cx, simulate, lefts, hasArt } from "./scene.mjs";
import { landscape, rideAlong, drying, FRAME, POSE_MS } from "../../ride.js";
import { EDGES, KM_PER_HOUR } from "../../scene.js";
import { empty, rateOf } from "../../ledger.js";
import { state } from "../../motion.js";
import { routeFor } from "../../journey.js";

const find = (tree, id) => [...walk(tree)].find(el => el.elId === id);
const images = tree => [...walk(tree)].filter(el => el.kind === "image");
const mod = new URL("../../", import.meta.url);

test("Expedition is the default, forty hours, in both settings and the standalone ledger", () => {
  const { options } = JSON.parse(readFileSync(new URL("../../layouts/silk-road.json", mod)));
  assert.equal(options.pace.default, "expedition");
  assert.ok(options.pace.choices.some(p => p.value === "expedition"));
  assert.equal(empty(1).settings.pace, "expedition");
  assert.ok(Math.abs(rateOf("expedition") * 144000000 - KM_PER_HOUR) < .001);
});

test("every edge works in both directions, including sea lanes and the actual seasonal art", () => {
  const biomes = new Set(), files = new Set();
  for (const e of EDGES) for (const rev of [false, true]) {
    const path = rev ? [e.b, e.a] : [e.a, e.b];
    for (const d of [0, .35, 1]) {
      const trip = { path, d }, season = rev ? "winter" : "summer";
      const land = landscape(trip, season);
      biomes.add(land.biome);
      assert.equal(land.edge, e);
      assert.equal(land.biome === "sea", !!e.sea);
      assert.ok(Math.abs(land.fraction - (rev ? 1-d : d)) < 1e-6);
      const tree = rideAlong({ trip, season, agent: {status: rev ? "working" : "idle"}, kind: "camel",
        sky: { hour: 18, dawn: 0, dusk: .6, night: .5 }, width: 1728, height: 420, elapsed: 2300 });
      for (const el of images(tree)) {
        files.add(el.src);
        for (const k of ["w","h","left","top"]) assert.ok(Number.isFinite(el.style[k]), el.src);
      }
    }
  }
  assert.equal(biomes.size, 8);
  for (const file of files) assert.ok(hasArt(file.replace("mods/silk-road/", "")), file);
});

test("the band opens on Ride Along once there is an agent, and stays on the map if left there", async () => {
  const open = (scene, role) => stage(scene, role, { bench: { ride: undefined } });
  const riding = (view) => !!find(view.render(), "ride-along"), cx = new Cx();
  localStorage.removeItem("ride");
  const { view } = await open("one", "band");
  assert.ok(riding(view));
  const agents = host.agents;
  host.agents = [];
  assert.ok(!riding(view), "nobody to ride with");
  host.agents = agents;
  assert.ok(riding(view), "the ride goes on when an agent is back");
  const { view: dialog } = await open("one", "dialog");
  assert.ok(!riding(dialog), "the dialog is the map");
  await dialog.close();
  view.key({ key: "r" }, cx, agents);
  assert.ok(!riding((await open("one", "band")).view), "left on the map");
  view.key({ key: "r" }, cx, agents);
  assert.ok(riding((await open("one", "band")).view));
  localStorage.removeItem("ride");
});

test("the correct landmark and river approach, then leave the scene", () => {
  const trip = {path:["changan","luoyang"], d:0};
  assert.equal(landscape(trip, "spring").site.mark.key, "changan");
  assert.equal(landscape({...trip, d:.5}, "spring").site, null);
  const e = EDGES.find(e => e.cross?.length && !e.sea);
  const [km, river] = e.cross[0];
  assert.equal(landscape({path:[e.a,e.b],d:km/e.km}, "spring").crossing.river, river);
});

test("Ride Along replaces the atlas, freezes on Still and restores the camera", async () => {
  const { view } = await stage("one","band",{camera:"close"});
  const cx = new Cx(), cam = {...view.cam}, zoom = view.zoom;
  find(view.render(),"ride-start").handlers.on_click({},cx);
  const first = view.render();
  assert.ok(find(first,"ride-along"));
  assert.ok(!find(first,"map"));
  assert.equal(view.paceNow("work",Date.now()), FRAME);
  assert.equal([...walk(first)].flatMap(el => el.loops).length,0);
  const near = tree => images(tree).find(el=>el.src.includes("ride/near-")).style.left;
  const legs = tree => images(tree).filter(el=>/ride\/walk-camel-(lead|rider)/.test(el.src)).map(el=>el.src);
  globalThis.__clock.t += FRAME;
  const second = view.render();
  assert.notEqual(near(first),near(second));
  state.still = true;
  const held = legs(view.render());
  globalThis.__clock.t += 3*FRAME;
  assert.deepEqual(legs(view.render()),held);
  state.still = false;
  find(second,"ride-return").handlers.on_click({},cx);
  assert.ok(find(view.render(),"map"));
  assert.deepEqual(view.cam,cam);
  assert.equal(view.zoom,zoom);
  view.key({key:"r"},cx,[{address:view.selected}]);
  assert.ok(find(view.render(),"ride-along"));
  view.key({key:"escape"},cx,[]);
  assert.ok(find(view.render(),"map"));
});

test("the Taklamakan has dune crests on every plane of its ground", () => {
  const desert = images(rideAlong({ trip: { path: ["khotan","keriya"], d: .31 }, season: "winter", agent: {status: "working"},
    kind: "camel", sky: { hour: 12, dawn: 0, dusk: 0, night: 0 }, width: 1344, height: 324, elapsed: 1000 }));
  for (const layer of ["valley", "road", "near"]) {
    assert.ok(desert.some(img => img.src.endsWith(`/${layer}-dunes.png`)));
  }
});

test("the Persian plain gives way to wooded foothills on the road to Kermanshah", () => {
  const path = ["baghdad", "kermanshah"];
  for (const season of ["spring", "summer", "autumn", "winter"]) {
    const plain = landscape({path, d:.44}, season);
    const hills = landscape({path, d:.8}, season);
    assert.equal(plain.valley, `persia-${season}-plain`);
    assert.equal(hills.valley, `persia-${season}-zagros`);
    assert.equal(landscape({path:[...path].reverse(), d:.56}, season).valley, plain.valley);
    for (const file of [`valley-${plain.valley}`, `valley-${hills.valley}`, `near-${plain.terrain}`, `road-${plain.terrain}`]) {
      assert.ok(hasArt(`art/ride/${file}.png`), file);
    }
  }
  assert.equal(landscape({path:["tus","merv"], d:.8}, "winter").terrain, "dunes");
  const other = landscape({path:["changan","luoyang"], d:.4}, "winter");
  assert.equal(other.terrain, other.biome);
});

test("the village stays registered with the grove while the caravan passes", () => {
  const frame = (d, elapsed) => {
    const tree = rideAlong({trip:{path:["tus","merv"], d}, season:"winter", agent:{status:"working"},
      kind:"horse", name:"horse", sky:{hour:12,dawn:0,dusk:0,night:0}, width:1536, height:360, elapsed});
    const left = key => images(tree).find(el=>el.src.includes(key)).style.left;
    return [left("/village-"), left("/valley-"), left("/near-")];
  };
  const [v, g] = frame(.025, 0);
  assert.deepEqual(frame(.025, 5000), frame(.025, 0), "only riding on moves the ground");
  const [v2, g2] = frame(.045, 10000);
  assert.ok(v2 < v);
  assert.ok(Math.abs((v2-v)-(g2-g)) <= 1);
});

test("horse tack remains attached when walking or blocked", () => {
  for (const status of ["working","blocked"]) {
    const tree = rideAlong({trip:{path:["tus","merv"],d:.3},season:"winter",agent:{status},
      kind:"horse", name:"horse", sky:{hour:12,dawn:0,dusk:0,night:0}, width:1536,height:360,elapsed:500});
    assert.ok(images(tree).some(el => el.src.includes("pennant-")),status);
    assert.ok([...walk(tree)].filter(el => el.kind === "path").length >= 4, status);
  }
});

test("Bisotun rises behind the valley and moves with the trees", () => {
  const offset = d => {
    const tree = rideAlong({trip: {path: ["bisotun", "kermanshah"], d}, season: "summer",
      agent: {status: "working"}, kind: "horse", sky: {hour: 12, dawn: 0, dusk: 0, night: 0},
      width: 1344, height: 324, elapsed: 1000});
    const layers = images(tree);
    const cliff = layers.findIndex(el => el.src.endsWith("/ride/site-bisotun.png"));
    const valley = layers.findIndex(el => el.src.includes("/valley-"));
    assert.ok(cliff >= 0 && cliff < valley);
    assert.ok(layers[cliff].style.w > 2.5 * layers[cliff].style.h);
    assert.ok(!layers.some(el => el.src.includes("/lm-")));
    return layers[cliff].style.left - layers[valley].style.left;
  };
  assert.equal(offset(.02), offset(.15));
});

test("green land dries to the dunes in steps, and a short strip shares its room", () => {
  const strip = (...runs) => runs.map(([terrain, from, to]) => ({ land: { terrain }, from, to }));
  const names = (pieces) => pieces.map((p) => p.step ?? p.land.terrain);
  assert.deepEqual(names(drying(strip(["fields", -Infinity, 0], ["dunes", 0, Infinity]))),
    ["fields", "steppe", "dust", "barren", "sand", "dunes"]);
  assert.deepEqual(names(drying(strip(["dunes", -Infinity, 0], ["persia-summer", 0, Infinity]))),
    ["dunes", "sand", "barren", "dust", "persia-summer"]);
  const oasis = drying(strip(["dunes", -Infinity, 0], ["fields", 0, 6], ["dunes", 6, Infinity]));
  assert.deepEqual(names(oasis), ["dunes", "sand", "barren", "dust", "steppe", "fields", "steppe", "dust", "barren", "sand", "dunes"]);
  oasis.slice(1).forEach((p, i) => assert.ok(Math.abs(p.from - oasis[i].to) < 1e-9 && p.to > p.from, `piece ${i + 1}`));
});

test("no stretch of ground is too short to read as a land of its own, except water", async () => {
  const { lands } = await import("../../ride.js");
  const look = (l) => `${l.biome}|${l.terrain}|${l.valley}`;
  for (const e of EDGES) for (const season of ["summer", "winter"]) for (let d = 0; d <= 1; d += .1) {
    const runs = [];
    for (const m of lands({ path: [e.a, e.b], d }, season)) {
      if (runs.length && look(runs.at(-1).land) === look(m.land)) runs.at(-1).to = m.to;
      else runs.push({ ...m });
    }
    for (const r of runs.slice(1, -1)) if (!["sea", "coast", "lake"].includes(r.land.biome)) assert.ok(r.to - r.from >= 40, `${e.a}>${e.b} ${season}: ${r.land.terrain} ${(r.to - r.from).toFixed(1)} km`);
  }
});

test("a change of ground comes in from ahead and moves with it, never fading", async () => {
  const { CLASSIC_ROUTE } = await import("../../routes.js");
  const ground = /ride\/(valley|road|near|ridge)-/, width = 1536;
  // Where each ground picture shows: its leftmost and rightmost pixels, and the columns it covers on average.
  const frame = (path, d) => {
    const out = new Map(), seen = (src, { left, top, w, h }) => {
      const a = Math.max(0, left), b = Math.min(width, left + w);
      if (b <= a) return;
      const [x, y, area, t0, t1] = out.get(src) ?? [width, 0, 0, Infinity, -Infinity];
      out.set(src, [Math.min(x, a), Math.max(y, b), area + (b - a) * h, Math.min(t0, top), Math.max(t1, top + h)]);
    };
    const visit = (el) => {
      if (!el || typeof el !== "object") return;
      if (el.style.overflow_hidden && el.style.absolute) {
        const srcs = new Set(el.kids.map((k) => k.src).filter((src) => ground.test(src)));
        for (const src of srcs) seen(src, el.style);
        for (const k of el.kids) if (ground.test(k.src)) assert.equal(k.style.opacity ?? 1, 1, k.src);
        return;
      }
      if (el.kind === "image" && ground.test(el.src)) {
        seen(el.src, el.style);
      }
      if (el.kind === "image" && ground.test(el.src)) assert.equal(el.style.opacity ?? 1, 1, el.src);
      for (const k of el.kids) visit(k);
    };
    visit(rideAlong({ trip: { path, d }, season: "summer", agent: { status: "idle" }, kind: "camel",
      sky: { hour: 12, dawn: 0, dusk: 0, night: 0 }, width, height: 360, elapsed: 0 }));
    return new Map([...out].map(([src, [a, b, area, t0, t1]]) => [src, [a, b, area / (t1 - t0)]]));
  };
  const edge = ([a, b]) => a < 24 || b > width - 24;
  for (const path of [["baghdad", "kermanshah"], ["tus", "merv", "bukhara"], CLASSIC_ROUTE.path.slice(0, 12)]) {
    const km = routeFor({ path }).km;
    let was = frame(path, 0), worst = 0, changes = 0;
    for (let k = .5; k < km; k += .5) {
      const now = frame(path, k / km);
      for (const [src, span] of now) {
        if (!was.has(src)) assert.ok(edge(span), `${src} appears mid-window at ${k} km`);
        else worst = Math.max(worst, Math.abs(span[2] - was.get(src)[2]));
      }
      for (const [src, span] of was) if (!now.has(src)) assert.ok(edge(span), `${src} vanishes mid-window at ${k} km`);
      changes += [...now.keys()].some((src) => !was.has(src));
      was = now;
    }
    assert.ok(changes > 0, path.join(">"));
    assert.ok(worst < 48, `${path.join(">")} jumps by ${worst}px`);
  }
});

test("Sultanhan and Suyab stand in grassland, not dunes", () => {
  for (const path of [["konya", "sultanhan"], ["taraz", "suyab"], ["karakol", "suyab"]])
    for (const season of ["summer", "winter"]) assert.notEqual(landscape({ path, d: .97 }, season).biome, "dunes", path.join(">"));
  assert.equal(landscape({ path: ["cherchen", "niya"], d: .5 }, "summer").biome, "dunes");
});

test("the road's caravans pass, company follows and speech shows in the ride", async () => {
  const { CLASSIC_ROUTE } = await import("../../routes.js");
  const { NPCS } = await import("../../encounters.js");
  const n = NPCS[0], d = (n.from + n.to) / 2, trip = { path: CLASSIC_ROUTE.path, d };
  // The moment NPC 0 reaches the traveller on its first lap.
  const now = ((n.dir > 0 ? (d - n.from) : (n.to - d)) / (n.to - n.from) - n.phase + 5) * n.period;
  const draw = (extra) => rideAlong({ trip, season: "summer", agent: { address: "me", status: "working" }, kind: "camel",
    sky: { hour: 12, dawn: 0, dusk: 0, night: 0 }, width: 1536, height: 360, elapsed: 0, now, ...extra });
  const camels = (tree) => images(tree).filter((el) => /walk-camel-rider-\d/.test(el.src)).length;
  assert.ok(camels(draw({})) >= 1, "the passing caravan shows");
  assert.equal(camels(draw({ still: true })), 0, "Still keeps the passers away");
  const tree = draw({ said: new Map([["me", "Dust in everything."], ["mate", "Water soon?"]]),
    company: [{ address: "mate", status: "working", kind: "horse", trip }] });
  assert.ok(find(tree, "ride-say"));
  assert.ok(find(tree, "ride-say-mate"));
  assert.ok(images(tree).some((el) => el.src.includes("walk-horse-lead")));
});

test("a camp unloads the animals, seats the traveller at the fire and lights it after dark", () => {
  const draw = (status, kind, night) => rideAlong({ trip: { path: ["tus", "merv"], d: .3 }, season: "summer", agent: { address: "me", status }, kind,
    sky: { hour: night ? 23 : 12, dawn: 0, dusk: 0, night: night ? 1 : 0, moonlight: .5 }, width: 1536, height: 360, elapsed: 0, now: 5000,
    said: new Map([["me", "Tea first, then the stars."]]) });
  for (const kind of ["camel", "horse", "monk"]) for (const status of ["done", "idle"]) {
    const files = images(draw(status, kind, false)).map((el) => el.src);
    assert.ok(files.some((f) => f.includes("/camp-fire-")), `${kind} ${status} fire`);
    assert.ok(files.some((f) => /camp-(tent|yurt)/.test(f)), `${kind} ${status} tent`);
    assert.ok(files.some((f) => f.includes(kind === "monk" ? "camp-sitter-monk-r" : "camp-sitter-r")), `${kind} ${status} sitter`);
    assert.ok(!files.some((f) => /walk-/.test(f)), `${kind} ${status} still loaded`);
  }
  const night = [...walk(draw("done", "camel", true))];
  const veil = night.findIndex((el) => el.style?.bg === "#0a1039");
  assert.ok(night.findIndex((el) => el.src?.includes("/camp-fire-")) > veil, "the fire burns over the night veil");
  assert.ok(find(draw("done", "camel", false), "ride-say"));
  const blocked = images(draw("blocked", "camel", false)).map((el) => el.src);
  assert.ok(blocked.some((f) => f.includes("brokenwheel")) && !blocked.some((f) => f.includes("/camp-")));
});

const PACED = { express: 1, caravan: 4, traveller: 8, expedition: 40, pilgrimage: 160 };
const paced = (path, km, rate, options = {}) => rideAlong({ trip: { path, d: km / routeFor({ path }).km, rate }, season: "summer", agent: { status: "working" },
  kind: "camel", sky: { hour: 12, dawn: 0, dusk: 0, night: 0 }, width: 1536, height: 360, elapsed: 0, ...options });
// The left edge of a picture that repeats, which may have come round again since `was`.
const tiled = (tree, layer) => Math.max(...lefts(tree, new RegExp(`/ride/${layer}-`)).filter((x) => x <= 0));
const moved = (from, to) => { const d = from - to; return d < -100 ? d + 768*2 : d; };

test("at every pace the road covers one stride for each of the party's, and planted feet stay put", async () => {
  const { WALK } = await import("../../ride-walk.js");
  const k = WALK["camel-lead"], path = ["nishapur", "rayy"];
  for (const [pace, hours] of Object.entries(PACED)) {
    const rate = KM_PER_HOUR / hours / 3600000, road = Math.max(768*.017 + 2, k.stride / (k.frames*POSE_MS) / rate), step = k.stride / k.frames / road;
    let was = null;
    for (let i = 0; i < k.frames*2; i++) {
      const tree = paced(path, 300 + i*step, rate), src = images(tree).find((el) => /walk-camel-(lead|rider-v\d)-\d/.test(el.src)).src;
      const pose = Number(src.match(/-(\d+)\.png$/)[1]), at = tiled(tree, "road") - images(tree).find((el) => el.src === src).style.left;
      if (was) {
        assert.equal((pose - was.pose + k.frames) % k.frames, 1, `${pace}: one pose on`);
        assert.ok(Math.abs(moved(was.at, at) - k.stride / k.frames * 2) <= 2, `${pace}: ${was.at} to ${at}`);
      }
      was = { pose, at };
    }
  }
});

test("in town the road, the gate, the street and the fields keep their places, the near ones passing faster", () => {
  const path = ["bukhara", "samarkand"], town = routeFor({ path }).km;
  for (const [pace, hours] of Object.entries(PACED)) {
    const rate = KM_PER_HOUR / hours / 3600000, a = paced(path, town - 24, rate), b = paced(path, town - 24 + rate*1000, rate);
    const gate = (tree) => lefts(tree, /samarkand-gate\.png/)[0], street = (tree) => lefts(tree, /samarkand-street-/)[0];
    const road = moved(tiled(a, "road"), tiled(b, "road")), fields = moved(tiled(a, "valley"), tiled(b, "valley"));
    assert.ok(Math.abs(gate(a) - gate(b) - road) <= 1, `${pace}: the gate stands on the road`);
    assert.ok(Math.abs(street(a) - street(b) - road) <= 1, `${pace}: so does the street`);
    assert.ok(fields < road/2 + 1, `${pace}: the fields lie behind (${fields}, ${road})`);
  }
});

test("the ground takes up the road's pace in small steps, with no line where fields, road and bank meet", () => {
  const path = ["nishapur", "rayy"], rate = KM_PER_HOUR / 40 / 3600000;
  const rows = (tree) => {
    const out = [];
    const visit = (el) => { for (const kid of el.kids ?? []) if (typeof kid === "object" && kid) {
      const src = JSON.stringify(kid).match(/ride\/blend-[\w-]+/);
      if (!src || kid.style?.overflow_hidden === undefined) visit(kid);
      else if (kid.style.left === 0) out.push([kid.style.top, tiled(kid, "blend")]);
    } };
    visit(tree);
    return new Map(out);
  };
  const a = paced(path, 300, rate), b = paced(path, 300 + rate*2000, rate), was = rows(a), now = rows(b);
  const paces = [...was].sort(([p], [q]) => p - q).map(([top, x]) => moved(x, now.get(top)));
  const all = [moved(tiled(a, "valley"), tiled(b, "valley")), ...paces.slice(0, 10), moved(tiled(a, "road"), tiled(b, "road")), ...paces.slice(10), moved(tiled(a, "near"), tiled(b, "near"))];
  assert.equal(all.length, 18, `rows: ${all}`);
  const most = (all[11] - all[0]) / 5;
  for (let i = 1; i < all.length; i++) assert.ok(all[i] >= all[i-1] - 1 && all[i] - all[i-1] <= most, `paces: ${all}`);
});

test("at every pace the fields pass at a seventh to half of the road's pace, and hamlets keep their spacing in the picture", () => {
  const path = ["hamadan", "rayy"], share = {}, seen = {};
  for (const [pace, hours] of Object.entries({ ...PACED, pilgrimage: 160 })) {
    const rate = KM_PER_HOUR / hours / 3600000, a = paced(path, 100, rate), b = paced(path, 100 + rate*8000, rate);
    share[pace] = moved(tiled(a, "valley"), tiled(b, "valley")) / moved(tiled(a, "road"), tiled(b, "road"));
    let n = 0;
    for (let km = 100; km < 180; km += 4) n += images(paced(path, km, rate)).filter((el) => /\/hamlet-[a-z]+-\d\.png/.test(el.src)).length;
    seen[pace] = n / 20;
  }
  for (const [pace, k] of Object.entries(share)) if (pace !== "express") assert.ok(k > .12 && k < .47, `${pace}: ${k}`);
  for (const [pace, n] of Object.entries(seen)) assert.ok(n > .8 && n < 3.2, `${pace}: ${n} hamlets in view (${JSON.stringify(seen)})`);
});

test("the dunes end in a last dune, sand thinning over the road and a low bank, each over the cut in its plane", () => {
  const draw = (path, km, season, night = 0) => rideAlong({ trip: { path, d: km / routeFor({ path }).km }, season, agent: { status: "working" },
    kind: "camel", sky: { hour: 12, dawn: 0, dusk: 0, night }, width: 1280, height: 305, elapsed: 1000 });
  const named = (tree, name) => images(tree).filter((el) => el.src.endsWith(`ride/${name}.png`));
  for (const [path, km, season] of [[["wuwei", "zhangye"], 47, "winter"], [["wuwei", "zhangye"], 153, "winter"], [["zhangye", "jiuquan"], 191, "summer"]])
    for (const layer of ["valley", "road", "near"]) {
      assert.equal(named(draw(path, km, season), `dune-end-${layer}`).length, 1, `${path} ${layer}`);
      assert.equal(named(draw(path, km, season, 1), `shade/dune-end-${layer}`).length, 1, `${path} ${layer} at night`);
      assert.ok(named(draw(path, km, season), `${layer}-dunes`).length <= 2, `${path} ${layer} is cut straight`);
    }
  // The last dune keeps its place among the others as the party rides by.
  const gaps = [140, 144, 147, 150, 153].map((km) => {
    const at = (name) => { const out = []; const visit = (el, x) => { for (const kid of el.kids ?? []) if (typeof kid === "object" && kid) {
      if (kid.kind === "image" && kid.src.endsWith(`ride/${name}.png`)) out.push(x + (kid.style.left ?? 0)); else visit(kid, x + (kid.style?.left ?? 0)); } };
      visit(draw(["wuwei", "zhangye"], km, "winter"), 0); return out[0]; };
    const tile = 768*305/180;
    return ((at("dune-end-valley") - at("valley-dunes")) % tile + tile) % tile;
  });
  for (const gap of gaps) assert.ok(Math.abs(gap - gaps[0]) <= 2, `places: ${gaps}`);
  assert.equal(images(draw(["khotan", "keriya"], 60, "winter")).filter((el) => el.src.includes("dune-end")).length, 0);
});

test("the party rides a little forward and back in the view, never fast enough to notice", () => {
  const path = ["nishapur", "rayy"], rate = KM_PER_HOUR / 4 / 3600000, xs = [];
  for (let s = 0; s < 150; s++) xs.push(images(paced(path, 100 + s*rate*1000, rate)).find((el) => /walk-camel-(lead|rider-v)/.test(el.src) && el.style.w > 170).style.left);
  const sweep = Math.max(...xs) - Math.min(...xs), fastest = Math.max(...xs.slice(1).map((x, i) => Math.abs(x - xs[i])));
  assert.ok(sweep > 60 && sweep <= 82, `${sweep} px`);
  assert.ok(fastest <= 5, `${fastest} px in a second`);
});

test("entering a ride replaces the calm heartbeat and repeated toggles keep a single timer", async () => {
  const { view, cx, scene } = await stage("one", "band");
  simulate(view, cx, scene, .1);
  for (let i = 0; i < 9; i++) view.toggleRide(cx);
  view.render();
  assert.equal(cx.tasks.filter(t => !t.done).length, 1);
  assert.equal(simulate(view, cx, scene, FRAME / 1000).renders, 1);
  assert.equal(view.rideElapsed, FRAME);
  const { renders } = simulate(view, cx, scene, 10);
  assert.ok(renders > 10000 / 160 && renders <= 1.2 * 10000 / 160, `${renders} redraws in 10 s`);
  assert.equal(cx.tasks.filter(t => !t.done).length, 1);
});

test("hidden and Still rides suspend the animation clock without a catch-up step", async () => {
  const { view, cx, scene } = await stage("one", "band");
  view.toggleRide(cx);
  view.render();
  simulate(view, cx, scene, .5);
  const elapsed = view.rideElapsed;
  host.visible = false;
  try {
    assert.equal(simulate(view, cx, scene, 5).renders, 0);
  } finally { host.visible = true; }
  view.render();
  assert.equal(view.rideElapsed, elapsed);
  view.toggleStill(cx);
  view.render();
  assert.ok(simulate(view, cx, scene, 6).renders <= 2);
  view.toggleStill(cx);
  view.render();
  assert.equal(view.rideElapsed, elapsed);
  simulate(view, cx, scene, FRAME / 1000);
  assert.equal(view.rideElapsed, elapsed + FRAME);
});

test("Ride Along brings the chosen agent's helpers, but not one on another machine, nor one that is an agent and rides on its own", async () => {
  const { view } = await stage("five","band",{camera:"close"});
  const cx = new Cx(), parent = view.selected, other = host.agents.find(a => a.address !== parent).address, live = { state: "live", status: "working", parent, created_ms: Date.now() - 3e5 };
  const terminals = host.terminals;
  host.terminals = [...terminals, { ...live, address: "t901", name: "cleanup" }, { ...live, address: "vm/t902", name: "plan", status: "done" },
    { ...live, address: other, name: "agent-helper" }];
  host.terminals = host.terminals.filter(k => k.parent !== parent || ["t901", "vm/t902", other].includes(k.address));
  try {
    find(view.render(),"ride-start").handlers.on_click({},cx);
    const texts = [...walk(view.render())].flatMap(el => el.kids.filter(k => typeof k === "string"));
    assert.ok(texts.some(t => /^1 helper {2}· {2}1 working$/.test(t)) && texts.some(t => /1 helper at vm$/.test(t)), texts.filter(t => /helper/.test(t)).join());
  } finally { host.terminals = terminals; }
});
