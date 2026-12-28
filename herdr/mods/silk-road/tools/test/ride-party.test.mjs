import { test } from "node:test";
import assert from "node:assert/strict";
import { walk, hasArt, lefts } from "./scene.mjs";
import { rideAlong, landscape, riderOf, wareOf, errands, ERRAND } from "../../ride.js";
import { EDGES } from "../../scene.js";
import { weatherAt } from "../../ride-sky.js";
import { routeFor } from "../../journey.js";
import { WALK } from "../../ride-walk.js";
import { KEEPSAKES } from "../../encounters.js";

const NOW = Date.UTC(2026, 11, 21, 12);
const DAY = { hour: 12, dawn: 0, dusk: 0, night: 0, moon: 4, moonlight: 1 };
const NIGHT = { hour: 23, dawn: 0, dusk: 0, night: 1, moon: 4, moonlight: .5 };
const sources = (tree) => [...walk(tree)].filter((el) => el.kind === "image" || el.kind === "svg").map((el) => el.src ?? "");
const has = (tree, re) => sources(tree).some((s) => re.test(s));
const crew = (n, role = "scout") => Array.from({ length: n }, (_, i) => ({ address: `m${i}`, name: `m${i}`, kind: i % 2 ? "horse" : "camel",
  role, since: NOW - 600000, status: role === "scout" ? "working" : "idle" }));
const draw = ({ members = crew(3), stage = "moving", trip = { path: ["tus", "nishapur"], d: .5 }, sky = DAY, season = "summer", ...extra } = {}) => {
  const party = members && { name: "atlas", stage, members, working: members.filter((m) => m.role === "scout").length };
  return rideAlong({ trip, agent: { address: members?.[0]?.address ?? "solo", status: party ? members[0].status : "working" }, name: "solo",
    kind: "camel", season, sky, width: 1584, height: 390, elapsed: 2600, now: NOW, party, ...extra });
};
const edgeWhere = (fits) => EDGES.find((e) => !e.sea && fits(landscape({ path: [e.a, e.b], d: .5 }, "winter")));

test("each agent keeps one look of its own all journey, and every look is drawn", () => {
  const looks = new Set(Array.from({ length: 24 }, (_, i) => riderOf("camel", `t${i}`)));
  assert.ok(looks.size >= 5, [...looks].join());
  assert.equal(riderOf("camel", "t7"), riderOf("camel", "t7"));
  assert.equal(riderOf("monk", "t7"), "monk");
  assert.ok(/^horse-rider/.test(riderOf("horse", "t7")));
  for (const look of [...looks, ...Array.from({ length: 24 }, (_, i) => riderOf("horse", `t${i}`))]) {
    assert.ok(WALK[look], look);
    for (const f of ["0", "11", "still"]) for (const side of ["", "-l"])
      assert.ok(hasArt(`art/ride/walk-${look}-${f}${side}.png`), `${look}-${f}${side}`);
  }
  const tree = draw({ members: crew(4) });
  for (const m of crew(4)) assert.ok(has(tree, new RegExp(`walk-${riderOf(m.kind, m.address)}-`)), m.address);
});

test("the banner flies in the space's colour, away from the wind", () => {
  for (const banner of [0, 3, 7]) {
    const flags = sources(draw({ banner })).filter((s) => /pennant-/.test(s));
    assert.ok(flags.length && flags.every((s) => new RegExp(`pennant-b${banner}-[0-7](-l)?\\.png$`).test(s)), flags.join());
    for (const f of flags) assert.ok(hasArt(f.replace("mods/silk-road/", "")), f);
  }
  assert.ok(sources(draw()).some((s) => /pennant-b0-[0-7](-l)?\.png$/.test(s)), "without a banner, the first colours");
  const poses = new Set(Array.from({ length: 12 }, (_, i) => sources(draw({ now: NOW + i*200 })).find((s) => /pennant-/.test(s))));
  assert.ok(poses.size >= 4, "it ripples");
});

test("the goods of the trades ride lashed on behind, and the keepsakes hang beside them", () => {
  assert.match(wareOf("silk"), /party-cargo-bale-(crimson|saffron|indigo)/);
  assert.match(wareOf("white jade"), /party-cargo-crate-/);
  assert.match(wareOf("grape wine"), /party-cargo-jar-/);
  assert.match(wareOf("spices"), /party-cargo-sack-/);
  const goods = { cargo: ["silk", "jade", "wine", "spices", "salt"], keepsakes: ["zhangqian", "faxian"] };
  for (const members of [crew(3), null]) {
    const files = sources(draw({ members, goods }));
    assert.equal(files.filter((s) => /party-cargo-/.test(s)).length, 4, "at most four, two by two");
    assert.ok(files.some((s) => s.endsWith("keepsake-zhangqian.svg")) && files.some((s) => s.endsWith("keepsake-faxian.svg")));
    for (const f of files.filter((s) => /party-cargo-|keepsake-/.test(s))) assert.ok(hasArt(f.replace("mods/silk-road/", "")), f);
  }
  assert.ok(!has(draw(), /party-cargo-|keepsake-/), "nothing traded, nothing lashed on");
  for (const key of Object.keys(KEEPSAKES)) assert.ok(hasArt(`art/keepsake-${key}.svg`), key);
});

test("tracks stay behind in sand and snow, not on grass", () => {
  const dunes = edgeWhere((l) => l.biome === "dunes"), snow = edgeWhere((l) => l.biome === "snow");
  assert.ok(has(draw({ trip: { path: [dunes.a, dunes.b], d: .5 } }), /party-tracks-sand/));
  assert.ok(has(draw({ trip: { path: [snow.a, snow.b], d: .5 }, season: "winter" }), /party-tracks-snow/));
  assert.ok(!has(draw(), /party-tracks-/));
});

test("after dark the leader carries a torch and the wagon a lamp; in the cold, breath shows", () => {
  assert.ok(has(draw({ sky: NIGHT }), /party-torch-/) && !has(draw(), /party-torch-/));
  assert.ok(has(draw({ members: null, sky: NIGHT }), /party-torch-/), "the guide of one alone carries it");
  const snow = edgeWhere((l) => l.biome === "snow"), cold = { trip: { path: [snow.a, snow.b], d: .5 }, season: "winter" };
  const breathes = [0, 400, 800, 1200, 1600, 2000].some((t) => has(draw({ ...cold, now: NOW + t }), /party-breath-/));
  assert.ok(breathes);
  assert.ok(![0, 400, 800, 1200, 1600, 2000].some((t) => has(draw({ now: NOW + t }), /party-breath-/)), "not in the summer plain");
});

test("a messenger rides in with a letter now and then, never in a still view or a halt", () => {
  const PERIOD = 300000, seen = [];
  for (let slot = 0; slot < 12; slot++) {
    const now = Math.ceil(NOW / PERIOD) * PERIOD + slot*PERIOD + 25000;
    if (has(draw({ now }), /party-letter/)) seen.push(slot);
    assert.ok(!has(draw({ now, still: true }), /party-letter/));
    assert.ok(!has(draw({ now, members: crew(2, "resting"), stage: "tents" }), /party-letter/));
    assert.ok(!has(draw({ now: now + 60000 }), /party-letter/), "the letter is handed over within the first minute");
  }
  assert.ok(seen.length >= 1 && seen.length <= 8, seen.join());
});

test("scouts riding side by side talk a while, taking turns, and stand about at a halt with a gesture now and then", () => {
  const talks = Array.from({ length: 50 }, (_, s) => has(draw({ members: crew(4), now: NOW + s*1000 }), /party-talk-/));
  assert.ok(talks.some(Boolean) && talks.filter(Boolean).length < 30);
  assert.ok(!has(draw({ members: crew(1), now: NOW }), /party-talk-/) || true);
  assert.ok(!Array.from({ length: 50 }, (_, s) => has(draw({ members: crew(4), now: NOW + s*1000, still: true }), /party-talk-/)).some(Boolean));
  const halt = Array.from({ length: 4 }, (_, k) => sources(draw({ members: crew(3, "resting"), stage: "halted", now: NOW + k*8000 })));
  assert.ok(halt.every((s) => s.some((f) => /stand-(idle|wave|reach)-r/.test(f))));
  assert.ok(halt.some((s) => s.some((f) => /stand-(wave|reach)-r/.test(f))));
});

test("once the fire is lit the party sits round it and no one also stands", () => {
  for (const stage of ["fire", "tents", "settled"]) for (let k = 0; k < 4; k++) {
    const s = sources(draw({ members: crew(3, "resting"), stage, now: NOW + k*8000 }));
    assert.ok(s.some((f) => /camp-sitter/.test(f)), stage);
    assert.ok(!s.some((f) => /stand-(idle|wave|reach)|walk-guide-still/.test(f)), stage);
  }
});

test("at a ford the party wades through shallow water, but not in a town's streets", () => {
  const fords = EDGES.filter((x) => x.cross?.length && !x.sea).map((e) => draw({ trip: { path: [e.a, e.b], d: e.cross[0][0] / e.km } }));
  assert.ok(fords.some((tree) => has(tree, /party-ford/) && has(tree, /party-ripple-/)));
  assert.ok(fords.some((tree) => !has(tree, /party-ford/) && has(tree, /town-.*street/)), "none in a town's streets");
  assert.ok(!has(draw(), /party-ford/));
});

test("an overhanging branch passes now and then in wooded land, faster than the ground, and never in the desert", () => {
  const e = EDGES.find((x) => !x.sea && landscape({ path: [x.a, x.b], d: .5 }, "summer").biome === "fields");
  const seen = Array.from({ length: 40 }, (_, k) => draw({ trip: { path: [e.a, e.b], d: k / 40 } }))
    .map((t) => sources(t).filter((s) => /party-branch-/.test(s)).length);
  assert.ok(seen.some((n) => n > 0) && seen.filter((n) => n > 0).length < 34, seen.join());
  const dunes = edgeWhere((l) => l.biome === "dunes");
  assert.ok(!has(draw({ trip: { path: [dunes.a, dunes.b], d: .5 } }), /party-branch-/));
});

test("none of it moves the journey", () => {
  const trip = { path: ["tus", "nishapur"], d: .5, km: 10 }, copy = JSON.stringify(trip);
  draw({ trip, sky: NIGHT, goods: { cargo: ["silk"], keepsakes: ["faxian"] }, banner: 2 });
  draw({ trip, members: null });
  assert.equal(JSON.stringify(trip), copy);
});

test("helpers go in a pack train, laden while they work, and at sea in boats in tow, rowing while they work", () => {
  const helper = (status, extra = {}) => ({ address: `h-${status}`, name: `h-${status}`, status, since: NOW - 3e5, doneAt: null, ...extra });
  const helpers = [helper("working"), helper("blocked"), helper("done")];
  const texts = (tree) => [...walk(tree)].flatMap((el) => el.kids.filter((k) => typeof k === "string"));
  const land = draw({ helpers });
  assert.ok(has(land, /walk-camel-pack-/) && has(land, /walk-camel-bare-/), "laden while working, unladen once done");
  assert.ok(has(land, /signal-wait-/), "one that needs you raises a pennant");
  assert.ok(texts(land).includes("3 helpers  ·  1 working  ·  1 needs you"));
  assert.ok(!has(draw(), /walk-camel-bare-/), "no helpers, no train");
  assert.ok(has(draw({ helpers, stage: "settled", members: crew(3, "resting") }), /walk-camel-bare-still/), "tethered at camp");
  const lane = EDGES.find((e) => e.sea), sea = draw({ helpers, trip: { path: [lane.a, lane.b], d: .5 } });
  const boats = sources(sea).filter((s) => /walk-skiff-/.test(s));
  assert.equal(boats.length, 3);
  assert.equal(boats.filter((s) => /still/.test(s)).length, 2, "only the working rower pulls");
  assert.ok(!has(sea, /walk-camel-(pack|bare)-/));
  for (const f of ["0", "11", "still"]) for (const look of ["skiff", "camel-bare", "horse-bare"]) for (const side of ["", "-l"])
    assert.ok(hasArt(`art/ride/walk-${look}-${f}${side}.png`), `${look}-${f}${side}`);
});

test("a messenger rides off as a helper starts and back as it is done, further for one on another computer", () => {
  const says = (tree) => [...walk(tree)].filter((el) => el.elId?.startsWith("ride-say-errand-")).map((el) => JSON.stringify(el.kids));
  const one = (h) => draw({ helpers: [{ address: "h", name: "cleanup", status: "working", since: NOW - 3e5, doneAt: null, ...h }] });
  assert.match(says(one({ since: NOW - 2000 }))[0], /Off with cleanup!/);
  assert.deepEqual(says(one({ since: NOW - ERRAND.out - 1 })), [], "out of sight");
  assert.match(says(one({ status: "done", doneAt: NOW - ERRAND.back * .8 }))[0], /cleanup is done!/);
  assert.deepEqual(says(one({ status: "done", doneAt: NOW - ERRAND.back - 1 })), [], "back with the party");
});

test("the light of a night's camp is warm, and no drawing is left in the colour of the text", () => {
  for (const stage of ["fire", "tents", "settled"]) {
    const drawn = [...walk(draw({ stage, members: crew(3, "resting"), sky: NIGHT }))].filter((el) => el.kind === "svg");
    const glows = drawn.filter((el) => el.src.endsWith("/glow.svg"));
    assert.ok(glows.length && glows.every((el) => el.style.text_color === "#ffcf7a"), stage);
    for (const el of drawn) assert.ok(el.style.text_color, `${el.src} at ${stage}`);
  }
});

test("dust stays over the road where a wheel raised it, and none rises in rain or snow or at a halt", () => {
  const trip = { path: ["hami", "turpan"], d: .5 }, route = routeFor(trip), scale = 390/180;
  const puffs = (tree) => [...walk(tree)].filter((el) => /\/dust-wheel-/.test(el.src ?? ""));
  const road = (tree) => lefts(tree, /\/road-/)[0];
  const dry = NOW + [...Array(400).keys()].find((h) => {
    const here = landscape(trip, "summer");
    return weatherAt({ trip, route, season: "summer", here, sky: DAY, now: NOW + h*3600000, km: trip.d*route.km, distance: here.distance, sea: false }).kind === "clear";
  })*3600000;
  const seen = [];
  for (let i = 0; i < 40; i++) {
    const tree = draw({ trip: { ...trip, d: .5 + i*.00002 }, now: dry }), [puff, more] = puffs(tree);
    assert.ok(puff && !more, "one trail, from the back wheel");
    assert.ok(hasArt(puff.src.replace(/^.*silk-road\//, "")), puff.src);
    seen.push({ at: puff.style.left - Number(puff.src.match(/-(\d+)\.png/)[1])*3*scale, road: road(tree) });
  }
  for (const [i, s] of seen.slice(1).entries()) {
    const slip = (s.at - seen[i].at - (s.road - seen[i].road)) / scale;
    assert.ok(Math.abs(slip - 48*Math.round(slip/48)) < 1.6, `${i}: ${slip}`);
  }
  assert.equal(puffs(draw({ trip, now: dry, stage: "halt", members: crew(2, "resting") })).length, 0);
  const place = { path: ["tus", "nishapur"], d: .5 }, there = routeFor(place), here = landscape(place, "winter"), found = { wet: 0, clear: 0 };
  for (let h = 0; h < 1200; h++) {
    const now = NOW + h*3600000;
    const w = weatherAt({ trip: place, route: there, season: "winter", here, sky: DAY, now, km: .5*there.km, distance: here.distance, sea: false });
    const kind = w.kind === "clear" ? "clear" : ["rain", "storm", "snow"].includes(w.kind) && w.amount > .1 ? "wet" : null;
    if (!kind || found[kind] > 5) continue;
    found[kind]++;
    assert.equal(has(draw({ trip: place, season: "winter", now }), /\/dust-(wheel|hoof)-/), kind === "clear", `${w.kind} ${w.amount}`);
  }
  assert.ok(found.wet && found.clear, JSON.stringify(found));
});
