import { test } from "node:test";
import assert from "node:assert/strict";
import { existsSync, readFileSync } from "node:fs";
import { stage, walk, Cx } from "./scene.mjs";
import { landscape, rideAlong, FRAME } from "../../ride.js";
import { EDGES, KM_PER_HOUR } from "../../scene.js";
import { empty, rateOf } from "../../ledger.js";
import { state } from "../../motion.js";

const find = (tree, id) => [...walk(tree)].find(el => el.elId === id);
const images = tree => [...walk(tree)].filter(el => el.kind === "image");
const mod = new URL("../../", import.meta.url);

test("Caravan is four hours in both settings and the standalone ledger", () => {
  const { options } = JSON.parse(readFileSync(new URL("../../layouts/silk-road.json", mod)));
  assert.equal(options.pace.default, "caravan");
  assert.ok(options.pace.choices.some(p => p.value === "caravan"));
  assert.equal(empty(1).settings.pace, "caravan");
  assert.ok(Math.abs(rateOf("caravan") * 14400000 - KM_PER_HOUR) < .001);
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
  assert.equal(biomes.size, 6);
  for (const file of files) assert.ok(existsSync(new URL(file.replace("mods/silk-road/", ""), mod)), file);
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
  globalThis.__clock.t += FRAME;
  const second = view.render();
  assert.notEqual(near(first),near(second));
  state.still = true;
  globalThis.__clock.t += FRAME;
  assert.equal(near(view.render()),near(second));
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

test("the Taklamakan has dune crests and a hazy skyline, without flattening mountains elsewhere", () => {
  const scene = path => images(rideAlong({ trip: { path, d: .31 }, season: "winter", agent: {status: "working"},
    kind: "camel", sky: { hour: 12, dawn: 0, dusk: 0, night: 0 }, width: 1344, height: 324, elapsed: 1000 }));
  const desert = scene(["khotan","keriya"]);
  for (const layer of ["valley", "road", "near"]) {
    assert.ok(desert.some(img => img.src.endsWith(`/${layer}-dunes.png`)));
  }
  const ridge = layers => layers.find(img => img.src.includes("/ridge-")).style;
  const mountains = scene(["tashkurgan","khunjerab"]);
  assert.ok(ridge(desert).opacity < ridge(mountains).opacity);
  assert.equal(ridge(mountains).opacity, 1);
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
      assert.ok(existsSync(new URL(`art/ride/${file}.png`, mod)), file);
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
  const [v, g, n] = frame(.025, 0), [v1, g1, n1] = frame(.025, 5000);
  assert.equal(v1-g1,v-g);
  assert.notEqual(n,n1);
  const [v2, g2] = frame(.045, 10000);
  assert.ok(v2 < v);
  assert.ok(Math.abs((v2-v)-(g2-g)) <= 1);
});

test("horse tack remains attached when walking, blocked or at camp", () => {
  for (const status of ["working","blocked","done","idle"]) {
    const tree = rideAlong({trip:{path:["tus","merv"],d:.3},season:"winter",agent:{status},
      kind:"horse", name:"horse", sky:{hour:12,dawn:0,dusk:0,night:0}, width:1536,height:360,elapsed:500});
    assert.ok(images(tree).some(el => el.src.includes("pennant-")),status);
    assert.equal(images(tree).filter(el => el.src.includes("horse-rope")).length,2,status);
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
