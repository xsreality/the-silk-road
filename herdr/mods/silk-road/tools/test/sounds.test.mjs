import { test } from "node:test";
import assert from "node:assert/strict";
import { existsSync, readFileSync } from "node:fs";
import { host } from "herdr";
import { stage } from "./scene.mjs";
import { landscape } from "../../ride.js";
import { CLASSIC_ROUTE } from "../../routes.js";
import { EDGES } from "../../scene.js";

const SEC = 1000, MIN = 60000;
const DAY = Date.UTC(2026, 6, 15, 12, 0, 0);
const mod = new URL("../../", import.meta.url);
const { options: LAYOUT } = JSON.parse(readFileSync(new URL("../../layouts/silk-road.json", mod)));

// Each case gets its own copy of sounds.js, so no timing or choice carries over.
let copies = 0;
async function fresh(options = {}) {
  localStorage.clear();
  Object.assign(host, { options, visible: true, checking: false, settings: { zoom: 1, sounds: { enabled: true } } });
  host.sounds.length = 0;
  return import(`../../sounds.js?copy=${++copies}`);
}

const place = (over = {}) => ({ biome: "steppe", alt: 800, land: "sogdiana", season: "summer", kind: "camel", sea: false,
  moving: true, wagon: false, camped: false, night: false, dusk: false, town: null, arrive: false, river: null, frozen: false,
  cinema: false, ...over });
const played = () => host.sounds.map((s) => s.replace("mods/silk-road/sounds/", ""));
const news = (status, text, at) => ({ status, text, at });

test("the place decides what is heard", async () => {
  const { ambienceFor, soundsAt } = await fresh();
  const top = (over) => ambienceFor(place(over), 0);
  const names = (over) => soundsAt(place(over)).map(([n]) => n);
  assert.equal(top({ biome: "dunes" }), "steps-camel-sand");
  assert.equal(top({ biome: "dunes", kind: "horse" }), "steps-horse-sand");
  assert.equal(top({ biome: "snow", kind: "horse", season: "winter" }), "steps-horse-snow");
  assert.equal(top({ biome: "alpine", alt: 2400, kind: "monk" }), "steps-foot-stone");
  assert.equal(top({ biome: "fields" }), "steps-camel-grass");
  assert.equal(top({ river: 4 }), "river-near");
  assert.equal(top({ river: 18 }), "river");
  assert.ok(names({ river: 35 }).includes("river-far"));
  assert.ok(!names({ river: 4, frozen: true }).some((n) => n.startsWith("river")), "a frozen river is silent");
  assert.equal(top({ biome: "sea", sea: true }), "waves");
  assert.ok(names({ biome: "sea", sea: true }).includes("sails"));
  assert.equal(top({ moving: false, camped: true }), "campfire");
  assert.equal(top({ moving: false, camped: true, night: true }), "campfire");
  assert.equal(top({ town: 5 }), "market");
  assert.ok(names({ town: 40 }).includes("town"));
  assert.ok(names({ wagon: true }).includes("creak") && !names({}).includes("creak"), "the wagon creaks only with a wagon");
  assert.ok(names({}).includes("bells") && !names({ kind: "horse" }).includes("bells"), "camels carry the bells");
  assert.ok(names({ kind: "horse" }).includes("whinny") && names({}).includes("groan"));
  assert.ok(names({ night: true }).includes("crickets") && !names({ night: true, season: "winter" }).includes("crickets"));
  assert.ok(names({ alt: 2400 }).includes("mountain") && names({ alt: 3500 }).includes("gale"));
  assert.ok(names({}).includes("sheep") && !names({ season: "winter" }).includes("sheep"));
});

test("music follows the land", async () => {
  const { musicFor } = await fresh();
  assert.equal(musicFor(place({ land: "china" }), 0), "music-east-pluck");
  assert.equal(musicFor(place({ land: "tarim" }), 0.9), "music-east-flute");
  assert.equal(musicFor(place({ land: "persia" }), 0), "music-west-pluck");
  assert.equal(musicFor(place({ land: "syria" }), 0.9), "music-west-flute");
  assert.equal(musicFor(place({ land: "india" }), 0), "music-india-pluck");
});

// Finds a point on the classic road that fits, scanning it a km at a time.
function spot(fits, season = "summer") {
  for (let k = 0; k < CLASSIC_ROUTE.km; k++) {
    const trip = { path: CLASSIC_ROUTE.path, d: k / CLASSIC_ROUTE.km }, l = landscape(trip, season);
    if (fits(l)) return trip;
  }
  throw new Error("no such place on the road");
}

test("the map hears the land under the chosen caravan", async () => {
  const { ambienceFor } = await import("../../sounds.js");
  const { view } = await stage("one", "dialog");
  const agent = { ...host.agents[0], status: "working" };
  view.parties = null;
  view.mode = "noon";
  const hear = (trip, a = agent, now = DAY) => {
    view.trips = { [a.address]: trip };
    const w = view.whereAbout(a, now);
    return { w, name: ambienceFor(w, 0) };
  };
  const feet = (w) => ({ camel: "camel", horse: "horse", monk: "foot" })[w.kind];

  const dunes = hear(spot((l) => l.biome === "dunes" && !l.crossing && !l.site));
  assert.equal(dunes.name, `steps-${feet(dunes.w)}-sand`);
  assert.equal(dunes.w.moving, true);

  const ford = hear(spot((l) => l.crossing && Math.abs(l.crossing.delta) < 5 && !l.site));
  assert.equal(ford.name, "river-near");
  const winter = hear(spot((l) => l.crossing?.ice && Math.abs(l.crossing.delta) < 5 && !l.site), agent, Date.UTC(2026, 0, 20, 12));
  assert.equal(winter.w.frozen, true);
  assert.ok(!winter.name.startsWith("river"));

  const town = hear(spot((l) => l.site && ["city", "town"].includes(l.site.kind) && Math.abs(l.site.delta) < 3 && !l.crossing));
  assert.equal(town.name, "market");
  assert.equal(town.w.arrive, true);

  const camp = hear(spot((l) => l.biome === "steppe" && !l.crossing && !l.site), { ...agent, status: "idle" });
  assert.equal(camp.w.camped, true);
  assert.equal(camp.name, "campfire");

  const lane = EDGES.find((e) => e.sea);
  const sea = hear({ path: [lane.a, lane.b], d: 0.5 });
  assert.equal(sea.w.sea, true);
  assert.equal(sea.name, "waves");

  view.parties = new Map([[agent.space, { working: 1 }]]);
  assert.equal(hear(spot((l) => l.biome === "dunes")).w.wagon, true, "an expedition's party has a wagon");
  view.parties = null;

  view.mode = "night";
  assert.equal(hear(spot((l) => l.biome === "steppe")).w.night, true);
  view.cinema = true;
  assert.equal(hear(spot((l) => l.biome === "steppe")).w.cinema, true);
  view.cinema = false;
});

test("ambience and music are off by default, in the layout and without it", async () => {
  for (const options of [{}, Object.fromEntries(Object.entries(LAYOUT).map(([k, o]) => [k, o.default]))]) {
    const { air, sound } = await fresh(options);
    assert.equal(sound().ambience, false);
    assert.equal(sound().music, "off");
    for (let t = 0; t < 2 * 3600 * SEC; t += 5 * SEC) air(place({ camped: true, moving: false, dusk: true }), DAY + t);
    assert.deepEqual(host.sounds, []);
  }
});

test("each volume picks its own file, and music off plays nothing", async () => {
  for (const level of ["low", "medium", "high"]) {
    const { listen, toggleAmbience, soundsAt } = await fresh({ cue_volume: level, ambience_volume: level, music: "off" });
    listen([], DAY);
    listen([news("trade", "Two caravans trade", DAY)], DAY);
    toggleAmbience(place({ biome: "dunes" }), DAY + MIN);
    const [cue, air] = played();
    assert.equal(cue, `${level}/trade.mp3`);
    assert.ok(soundsAt(place({ biome: "dunes" })).some(([n]) => air === `${level}/${n}.mp3`), air);
  }
  const { air, sound } = await fresh({ music: "low" });
  assert.equal(sound().music, "low");
  for (let t = 0; t < 3600 * SEC; t += 5 * SEC) air(place({ camped: true, moving: false, land: "india" }), DAY + t);
  assert.ok(played().length > 0 && played().every((p) => /^low\/music-india-(pluck|flute)\.mp3$/.test(p)), played().join());
});

test("mute silences cues, ambience and music", async () => {
  const { listen, air, toggleAmbience, toggleSound, sound } = await fresh({ music: "high" });
  toggleAmbience(place(), DAY);
  toggleSound(DAY + SEC);
  assert.equal(sound().on, false);
  host.sounds.length = 0;
  listen([], DAY);
  listen([news("blocked", "A wheel breaks", DAY + 2 * SEC)], DAY + 2 * SEC);
  for (let t = 0; t < 3600 * SEC; t += 5 * SEC) air(place({ camped: true, moving: false }), DAY + t);
  assert.deepEqual(host.sounds, []);
});

test("trouble still sounds at medium when cues are low", async () => {
  const { listen } = await fresh({ cue_volume: "low" });
  listen([], DAY);
  listen([news("blocked", "A sandstorm closes in", DAY)], DAY);
  listen([news("blocked", "Vultures circle", DAY + MIN), news("blocked", "A sandstorm closes in", DAY)], DAY + MIN);
  listen([news("trade", "Two caravans trade", DAY + 2 * MIN)], DAY + 2 * MIN);
  assert.deepEqual(played(), ["medium/sandstorm.mp3", "medium/vultures.mp3", "low/trade.mp3"]);
  const high = await fresh({ cue_volume: "high" });
  high.listen([], DAY);
  high.listen([news("blocked", "A wheel breaks", DAY)], DAY);
  assert.deepEqual(played(), ["high/crack.mp3"]);
});

// Lives through `minutes` of renders a second apart and returns when each sound played.
function live(air, where, minutes, start = DAY, cue = null) {
  const log = [];
  for (let t = start; t < start + minutes * MIN; t += SEC) {
    const before = host.sounds.length;
    if (cue && t === cue.at) cue.fire(t);
    air(typeof where === "function" ? where(t) : where, t);
    for (const s of host.sounds.slice(before)) log.push({ t, s });
  }
  return log;
}

test("ambience and music keep apart and give way to cues", async () => {
  const { air, listen, toggleAmbience } = await fresh({ music: "medium" });
  toggleAmbience(place(), DAY - SEC);
  listen([], DAY);
  const cueAt = DAY + 47 * MIN;
  const log = live(air, place({ camped: true, moving: false, dusk: true }), 180, DAY,
    { at: cueAt, fire: (t) => listen([news("blocked", "A wheel breaks", t)], t) });
  const back = log.filter(({ s }) => !s.endsWith("/crack.mp3"));
  const music = back.filter(({ s }) => s.includes("/music-")), airs = back.filter(({ s }) => !s.includes("/music-"));
  assert.ok(music.length >= 2 && airs.length >= 20, `${music.length} music, ${airs.length} ambience`);
  for (let i = 1; i < back.length; i++) assert.ok(back[i].t - back[i - 1].t >= 25 * SEC, "background clips never overlap");
  for (let i = 1; i < airs.length; i++) assert.ok(airs[i].t - airs[i - 1].t >= 3 * MIN, "on the map the place comes every few minutes");
  for (let i = 1; i < music.length; i++) assert.ok(music[i].t - music[i - 1].t >= 10 * MIN, "music is rare");
  assert.ok(log.some(({ t, s }) => t === cueAt && s.endsWith("/crack.mp3")), "the cue plays");
  assert.ok(!back.some(({ t }) => t > cueAt && t < cueAt + 20 * SEC), "nothing else right after a cue");
});

test("riding along brings the place more often, never on top of itself", async () => {
  const { air, toggleAmbience } = await fresh();
  toggleAmbience(place(), DAY);
  const map = live(air, place(), 2, DAY + SEC);
  assert.deepEqual(map, [], "the map waits minutes");
  const ride = live(air, place({ cinema: true }), 30, DAY + 2 * MIN);
  assert.equal(ride[0]?.t, DAY + 2 * MIN, "opening Ride Along shortens the wait at once");
  assert.ok(ride.length >= 14, `${ride.length} clips in half an hour`);
  for (let i = 1; i < ride.length; i++) {
    const gap = ride[i].t - ride[i - 1].t;
    assert.ok(gap >= 45 * SEC && gap <= 101 * SEC, `gap ${gap / SEC} s`);
  }
});

test("no sound while checking or hidden", async () => {
  for (const quiet of [{ checking: true }, { visible: false }, { settings: { sounds: { enabled: false } } }]) {
    const { air, listen, toggleAmbience } = await fresh({ music: "high" });
    Object.assign(host, quiet);
    toggleAmbience(place(), DAY);
    listen([], DAY);
    listen([news("blocked", "A wheel breaks", DAY)], DAY);
    live(air, place({ camped: true, moving: false }), 60);
    assert.deepEqual(host.sounds, [], JSON.stringify(quiet));
  }
});

test("the newest choice wins, from a saved copy or from Settings", async () => {
  const seen = { sounds: null, ambience: null, cue_volume: "medium", ambience_volume: "medium", music: "off" };
  const { tuneIn, sound } = await fresh({ cue_volume: "medium", ambience_volume: "medium", music: "off" });
  localStorage.setItem("audio", JSON.stringify({ on: true, ambience: true, cues: "low", airs: "high", music: "low", at: DAY, seen }));
  tuneIn();
  host.options = { cue_volume: "medium", ambience_volume: "medium", music: "off" };
  assert.equal(sound().music, "low", "the saved copy is newer than the options already seen");
  host.options = { cue_volume: "medium", ambience_volume: "medium", music: "high" };
  assert.equal(sound().music, "high");
  assert.equal(sound().airs, "high");
  assert.equal(JSON.parse(localStorage.getItem("audio")).music, "high");
});

test("a layout without the volume options is read once, not saved again at every look", async () => {
  const { sound } = await fresh({ sounds: "on", ambience: "off" });
  localStorage.setItem("audio", JSON.stringify({ on: true, ambience: false, at: 1, seen: { sounds: "on", ambience: "off" } }));
  const { tuneIn } = await import(`../../sounds.js?copy=${copies}`);
  tuneIn();
  sound();
  const writes = localStorage.writes;
  for (let i = 0; i < 20; i++) sound();
  assert.equal(localStorage.writes, writes);
  assert.equal(sound().music, "off");
});

test("the map's buttons switch sounds and ambience, and say so", async () => {
  const { toggleSound, toggleAmbience, sound } = await fresh();
  toggleAmbience(place({ biome: "dunes" }), DAY);
  assert.equal(sound().ambience, true);
  assert.equal(played().length, 1, "switching ambience on plays the place at once");
  toggleSound(DAY + SEC);
  assert.equal(sound().on, false);
  toggleAmbience(place(), DAY + 2 * SEC);
  assert.ok(sound().on && sound().ambience, "ambience that was muted unmutes rather than going off");
  toggleAmbience(place(), DAY + 3 * SEC);
  assert.equal(sound().ambience, false);
  const main = readFileSync(new URL("main.js", mod), "utf8");
  assert.match(main, /Click to mute every sound/);
  assert.match(main, /more often as you ride along/);
});

test("the layout's sound options parse, with the right defaults", async () => {
  const { VOLUMES } = await fresh();
  const values = (k) => LAYOUT[k].choices.map((c) => c.value);
  assert.equal(LAYOUT.sounds.default, "on");
  assert.equal(LAYOUT.ambience.default, "off");
  assert.equal(LAYOUT.cue_volume.default, "medium");
  assert.equal(LAYOUT.ambience_volume.default, "medium");
  assert.equal(LAYOUT.music.default, "off");
  assert.deepEqual(values("cue_volume"), VOLUMES);
  assert.deepEqual(values("ambience_volume"), VOLUMES);
  assert.deepEqual(values("music"), ["off", ...VOLUMES]);
  for (const k of ["sounds", "ambience", "cue_volume", "ambience_volume", "music"]) {
    assert.equal(LAYOUT[k].kind, "choice");
    assert.ok(values(k).includes(LAYOUT[k].default), k);
    assert.ok(LAYOUT[k].label && LAYOUT[k].description, k);
  }
});

test("every sound it can play is on disk", async () => {
  const { NAMES, VOLUMES, ambienceFor, soundsAt, musicFor, listen } = await fresh();
  for (const name of [...NAMES.cues, ...NAMES.ambience, ...NAMES.music]) {
    for (const v of VOLUMES) assert.ok(existsSync(new URL(`sounds/${v}/${name}.mp3`, mod)), `${v}/${name}`);
  }
  const heard = new Set();
  for (const biome of ["fields", "steppe", "dunes", "sand", "dust", "barren", "alpine", "snow", "sea"])
    for (const kind of ["camel", "horse", "monk"]) for (const season of ["spring", "summer", "autumn", "winter"])
      for (const [moving, camped] of [[true, false], [false, true], [false, false]]) for (const night of [false, true])
        for (const alt of [300, 2400, 3500]) for (const river of [null, 5, 20, 35]) for (const town of [null, 5, 30]) {
          const w = place({ biome, sea: biome === "sea", kind, season, moving, camped, night, alt, river, town, wagon: true });
          for (const [name] of soundsAt(w)) heard.add(name);
          assert.ok(NAMES.ambience.includes(ambienceFor(w, 0.99)));
        }
  assert.deepEqual([...heard].sort(), [...NAMES.ambience].sort(), "every ambience can be heard somewhere");
  for (const land of ["china", "tibet", "gandhara", "persia", "rome", undefined]) {
    for (const roll of [0, 0.9]) assert.ok(NAMES.music.includes(musicFor(place({ land }), roll)));
  }
  listen([], DAY);
  const lines = [["blocked", "A sandstorm closes in"], ["blocked", "A snowstorm closes in"], ["blocked", "Vultures circle"],
    ["blocked", "A wheel breaks"], ["famous", "Marco Polo rides in"], ["idle", "It reaches Constantinople"], ["trade", "Two trade"],
    ["feast", "A feast"], ["working", "It sets out on the road"], ["working", "Rides on"], ["done", "Makes camp"]];
  lines.forEach(([status, text], i) => listen([news(status, text, DAY + i * MIN)], DAY + i * MIN));
  assert.deepEqual(played().map((p) => p.split("/")[1].replace(".mp3", "")).sort(), [...NAMES.cues].sort());
});
