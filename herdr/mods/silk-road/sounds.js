// The sounds of the road: a short cue when the chronicle has news and, if wanted, the place a caravan is in and now
// and then a few notes of the music of its land.
import { playSound, settings, window, checking, layoutOptions } from "herdr";

const DIR = "mods/silk-road/sounds";
const SEC = 1000, MIN = 60000;
// Cues come no closer than this, except a caravan in trouble. Ambience and music wait a while after a cue and after
// each other; no clip lasts longer than about eight seconds, so none overlap.
const GAP = 6 * SEC, AFTER_CUE = 20 * SEC, APART = 25 * SEC;
// Riding along, the road is what you watch, so the place is heard more often than on the map.
const AIR_EVERY = { map: [3 * MIN, 6 * MIN], ride: [45 * SEC, 100 * SEC] };
const MUSIC_EVERY = { map: [10 * MIN, 20 * MIN], ride: [3 * MIN, 6 * MIN] };
const MUSIC_RETRY = { map: 2 * MIN, ride: 30 * SEC };
// Each sound is built at these volumes, as Herdr plays a file at one loudness.
export const VOLUMES = ["low", "medium", "high"];

// The first that fits a chronicle line is its cue. Earlier in the list is more urgent when news comes together.
const CUES = [
  [(e) => e.status === "blocked" && /closes in/.test(e.text), (e) => (/snowstorm/.test(e.text) ? "snowstorm" : "sandstorm")],
  [(e) => e.status === "blocked" && /Vultures/.test(e.text), () => "vultures"],
  [(e) => e.status === "blocked", () => "crack"],
  [(e) => e.status === "famous", () => "horn"],
  [(e) => /reaches Constantinople|is home in Chang'an/.test(e.text), () => "arrive"],
  [(e) => e.status === "trade", () => "trade"],
  [(e) => e.status === "feast", () => "drums"],
  [(e) => /sets out on the road/.test(e.text), () => "setout"],
  [(e) => e.status === "working", () => "bell"],
  [(e) => e.status === "done" || e.status === "idle", () => "camp"],
];
// Trouble is never played below this, whatever the cue volume.
const URGENT = new Set(["crack", "vultures", "sandstorm", "snowstorm"]), URGENT_AT_LEAST = "medium";

const STEPS = ["camel", "horse", "foot"].flatMap((b) => ["sand", "stone", "snow", "grass"].map((g) => `steps-${b}-${g}`));
export const NAMES = {
  cues: ["sandstorm", "snowstorm", "vultures", "crack", "horn", "arrive", "trade", "drums", "setout", "bell", "camp"],
  ambience: ["wind", "gale", "mountain", "river-far", "river", "river-near", "town", "market", "crickets", "owl", "cuckoo",
    "birds", "sheep", "groan", "whinny", "road", "bells", "creak", "campfire", "waves", "sails", ...STEPS],
  music: ["east", "west", "india"].flatMap((r) => [`music-${r}-pluck`, `music-${r}-flute`]),
};

// One state for every copy of the mod, so a sound is heard once. Each copy saves the choice; the newest wins at start.
// `seen` is what the layout's options said last time we looked.
const audio = { on: true, ambience: false, cues: "medium", airs: "medium", music: "off", at: 0, seen: null };
let heard = null, lastCue = 0, lastAir = -Infinity, airRoll = 0, lastMusic = null, musicRoll = 0, musicTry = 0,
  lastBack = -Infinity;

const key = (e) => `${e.at}|${e.text}`;
const play = (name, volume) => playSound(`${DIR}/${volume}/${name}.mp3`);
const allowed = () => audio.on && !checking() && window()?.visible && settings()?.sounds?.enabled !== false;
const cueVolume = (name) => URGENT.has(name) && VOLUMES.indexOf(audio.cues) < VOLUMES.indexOf(URGENT_AT_LEAST)
  ? URGENT_AT_LEAST : audio.cues;

export function tuneIn() {
  try {
    const mine = JSON.parse(localStorage.getItem("audio") ?? "null");
    if (mine && mine.at > audio.at) Object.assign(audio, mine);
  } catch { /* a damaged choice keeps the default */ }
  return audio;
}

// A layout option, or null when the shown layout does not have it.
export function option(key, all = null) {
  try {
    const value = (all ?? layoutOptions())?.[key];
    return typeof value === "string" ? value : null;
  } catch { return null; }
}

// What each layout option sets. The map's buttons also switch sounds and ambience, so those two follow only a change.
const OPTIONS = {
  sounds: (v) => ({ on: v === "on" }),
  ambience: (v) => ({ ambience: v === "on" }),
  cue_volume: (v) => VOLUMES.includes(v) && { cues: v },
  ambience_volume: (v) => VOLUMES.includes(v) && { airs: v },
  music: (v) => (v === "off" || VOLUMES.includes(v)) && { music: v },
};
const BUTTONS = new Set(["sounds", "ambience"]);

// The latest change wins: an option changed in Settings switches the sounds, as the map's buttons do.
function follow() {
  let all = null;
  try { all = layoutOptions(); } catch { /* no layout */ }
  const now = Object.fromEntries(Object.keys(OPTIONS).map((k) => [k, option(k, all)]));
  if (Object.values(now).every((v) => v == null)) return;
  const was = audio.seen, change = {};
  for (const [k, set] of Object.entries(OPTIONS)) {
    if (now[k] && (was ? now[k] !== was[k] : !BUTTONS.has(k))) Object.assign(change, set(now[k]));
  }
  if (was && Object.keys(OPTIONS).some((k) => now[k] !== (was[k] ?? null))) choose({ ...change, seen: now }, Date.now());
  else if (!was) choose({ ...change, seen: now }, audio.at);
}

export const sound = () => { follow(); return audio; };

function choose(change, now) {
  Object.assign(audio, change, { at: now });
  localStorage.setItem("audio", JSON.stringify(audio));
}

// Turning sounds on plays a bell, so you hear what you chose.
export function toggleSound(now = Date.now()) {
  choose({ on: !audio.on }, now);
  if (allowed()) { play("bell", audio.cues); lastCue = now; }
}

// Ambience that is on but muted counts as off: switching it on unmutes.
export function toggleAmbience(where, now = Date.now()) {
  choose(audio.ambience && audio.on ? { ambience: false } : { ambience: true, on: true }, now);
  if (audio.ambience) air(where, now, true);
}

// Plays the most urgent cue among chronicle lines no copy has sounded yet. Lines already there at start stay quiet.
export function listen(events, now) {
  follow();
  const newest = events[0] ? key(events[0]) : null;
  if (heard === null || newest === heard) { heard = newest ?? heard ?? ""; return; }
  const fresh = [];
  for (const e of events) {
    if (key(e) === heard) break;
    fresh.push(e);
  }
  heard = newest;
  if (!allowed()) return;
  let best = null;
  for (const e of fresh) {
    const i = CUES.findIndex(([fits]) => fits(e));
    if (i >= 0 && (!best || i < best.i)) best = { i, name: CUES[i][1](e) };
  }
  if (!best || (now - lastCue < GAP && !URGENT.has(best.name))) return;
  play(best.name, cueVolume(best.name));
  lastCue = now;
}

const GROUND = { dunes: "sand", sand: "sand", dust: "sand", coast: "sand", barren: "stone", alpine: "stone", snow: "snow" };
const groundOf = (w) => (w.terrain === "lake-ice" ? "snow" : GROUND[w.biome]) ?? (w.alt > 2200 ? "stone" : "grass");
const FEET = { camel: "camel", horse: "horse", monk: "foot" }, CALLS = { camel: "groan", horse: "whinny" };

// What can be heard at `where`, each with a weight: the nearer and more particular, the heavier.
export function soundsAt(w) {
  const out = [], add = (name, weight) => out.push([name, weight]);
  const cold = w.season === "winter" || w.biome === "snow" || w.biome === "alpine";
  const warm = !cold && (w.season === "spring" || w.season === "summer");
  const ground = groundOf(w), steps = `steps-${FEET[w.kind] ?? "camel"}-${ground}`;
  if (w.sea) {
    add("waves", 3);
    add("sails", w.moving ? 3 : 1);
    return out;
  }
  if (w.biome === "coast") add("waves", 4);
  if (w.biome === "lake" && w.terrain !== "lake-ice") add("waves", 2);
  if (w.river != null && !w.frozen) add(w.river < 10 ? "river-near" : w.river < 25 ? "river" : "river-far", w.river < 25 ? 8 : 4);
  if (w.night) {
    if (w.camped) add("campfire", 5);
    if (w.moving) add(steps, 3);
    add(warm ? "crickets" : cold ? "wind" : "owl", 3);
    return out;
  }
  if (w.town != null) add(w.town < 15 ? "market" : "town", w.town < 15 ? 7 : 4);
  if (w.moving) {
    add(steps, 5);
    if (w.kind === "camel") add("bells", 3);
    if (w.kind === "camel" && ground === "sand") add("road", 2);
    if (w.wagon) add("creak", 2);
  } else if (w.camped) add("campfire", 6);
  else add("wind", 2);
  if (CALLS[w.kind]) add(CALLS[w.kind], 1.5);
  if (w.alt > 2800) add("gale", 2);
  else if (w.alt > 2000 || w.biome === "alpine") add("mountain", 3);
  else if (!w.moving) add("wind", 1);
  if (warm && ground === "grass") {
    add("birds", 2);
    add("sheep", 1.5);
    add("cuckoo", 1);
  }
  return out;
}

// One sound of the place; a low `roll` (0 to 1) picks the heaviest.
export function ambienceFor(where, roll = 0) {
  const all = soundsAt(where).sort((a, b) => b[1] - a[1]);
  let left = roll * all.reduce((s, [, w]) => s + w, 0);
  for (const [name, weight] of all) if ((left -= weight) < 0) return name;
  return all.at(-1)?.[0] ?? "wind";
}

const REGION = { china: "east", tarim: "east", gobi: "east", tibet: "east", india: "india", gandhara: "india" };
export const musicFor = (where, roll = 0) => `music-${REGION[where.land] ?? "west"}-${roll < 0.5 ? "pluck" : "flute"}`;
// How likely music is when its time comes: most at an arrival, at dusk and at camp.
const mood = (w) => (w.arrive || w.dusk ? 0.9 : w.camped ? 0.7 : 0.25);

// The place a caravan is in, and now and then its music. `where` is { biome, alt, land, season, night, dusk, sea,
// moving, camped, wagon, kind, river and town (km away, or null), frozen, arrive, cinema }.
export function air(where, now, soon = false) {
  follow();
  if (!where || !allowed()) return;
  const view = where.cinema ? "ride" : "map";
  lastMusic ??= now;
  const due = (last, roll, [lo, hi]) => now >= last + lo + roll * (hi - lo);
  const calm = now - lastCue >= AFTER_CUE && now - lastBack >= APART;
  if (audio.ambience && (soon || (calm && due(lastAir, airRoll, AIR_EVERY[view])))) {
    play(ambienceFor(where, Math.random()), audio.airs);
    lastAir = lastBack = now;
    airRoll = Math.random();
  } else if (audio.music !== "off" && calm && now >= musicTry && due(lastMusic, musicRoll, MUSIC_EVERY[view])) {
    if (Math.random() < mood(where)) {
      play(musicFor(where, Math.random()), audio.music);
      lastMusic = lastBack = now;
      musicRoll = Math.random();
    } else musicTry = now + MUSIC_RETRY[view];
  }
}
