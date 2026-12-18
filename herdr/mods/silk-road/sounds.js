// The sounds of the road: a short cue when the chronicle has news, and now and then, if wanted, the place a caravan is in.
import { playSound, settings, window, checking, layoutOptions } from "herdr";
import { STOPS, CROSSINGS } from "./scene.js";
import { altAt } from "./journey.js";
import { seasonOn, today } from "./calendar.js";

const DIR = "mods/silk-road/sounds";
const SEC = 1000, MIN = 60000;
// Cues come no closer than this, except a caravan in trouble; ambience waits a few minutes and gives way to cues.
const GAP = 6 * SEC, AIR_EVERY = [3 * MIN, 6 * MIN], AIR_AFTER_CUE = 20 * SEC;
// The deserts the road crosses: Gobi and Taklamakan, Karakum, Syria.
const DESERTS = [[0.13, 0.37], [0.58, 0.63], [0.85, 0.89]];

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
const URGENT = new Set(["crack", "vultures", "sandstorm", "snowstorm"]);

// One state for every copy of the mod, so a sound is heard once. Each copy saves the choice; the newest wins at start.
// `seen` is what the layout's options said last time we looked.
const audio = { on: true, ambience: false, at: 0, seen: null };
let heard = null, lastCue = 0, nextAir = 0;

const key = (e) => `${e.at}|${e.text}`;
const play = (name) => playSound(`${DIR}/${name}.mp3`);
const allowed = () => audio.on && !checking() && window()?.visible && settings()?.sounds?.enabled !== false;

export function tuneIn() {
  try {
    const mine = JSON.parse(localStorage.getItem("audio") ?? "null");
    if (mine && mine.at > audio.at) Object.assign(audio, mine);
  } catch { /* a damaged choice keeps the default */ }
  return audio;
}

// A layout option, or null when the shown layout does not have it.
export function option(key) {
  try {
    const value = layoutOptions()?.[key];
    return typeof value === "string" ? value : null;
  } catch { return null; }
}

// The latest change wins: an option changed in Settings switches the sounds, as the map's buttons do.
function follow() {
  const now = { sounds: option("sounds"), ambience: option("ambience") };
  if (now.sounds == null && now.ambience == null) return;
  const was = audio.seen;
  if (was && (now.sounds !== was.sounds || now.ambience !== was.ambience)) {
    const change = { seen: now };
    if (now.sounds !== was.sounds && now.sounds) change.on = now.sounds === "on";
    if (now.ambience !== was.ambience && now.ambience) change.ambience = now.ambience === "on";
    choose(change, Date.now());
  } else if (!was) choose({ seen: now }, audio.at);
}

export const sound = () => { follow(); return audio; };

function choose(change, now) {
  Object.assign(audio, change, { at: now });
  localStorage.setItem("audio", JSON.stringify(audio));
}

// Turning sounds on plays a bell, so you hear what you chose.
export function toggleSound(now = Date.now()) {
  choose({ on: !audio.on }, now);
  if (allowed()) { play("bell"); lastCue = now; }
}

export function toggleAmbience(where, now = Date.now()) {
  choose({ ambience: !audio.ambience }, now);
  nextAir = 0;
  if (audio.ambience && !audio.on) choose({ on: true }, now);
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
  play(best.name);
  lastCue = now;
}

function placeOf(where, now) {
  const hour = new Date(now).getHours(), night = hour < 6 || hour >= 20;
  const s = seasonOn(today(now)), season = s.t >= 0.5 ? s.to : s.from;
  const d = where.d, near = (list, r) => list.some((p) => Math.abs(p.d - d) < r);
  if (night) return season === "summer" || (season === "spring" && hour % 2 === 0) ? "crickets" : "owl";
  if (near(CROSSINGS.filter((c) => !(c.ice && season === "winter")), 0.006)) return "river";
  if (altAt(d) > 2800) return "gale";
  if (near(STOPS, 0.005)) return "town";
  if (DESERTS.some(([a, b]) => d >= a && d <= b)) return "wind";
  if ((season === "spring" || season === "summer") && Math.floor(now / MIN) % 3 === 0) return "cuckoo";
  return where.camped ? "wind" : "road";
}

// Every few minutes, a few seconds of the place `where` ({d, camped}) is in: wind, water, a town, the night.
export function air(where, now, soon = false) {
  if (!audio.ambience || !where || !allowed()) return;
  if (!soon && (now < nextAir || now - lastCue < AIR_AFTER_CUE)) return;
  play(placeOf(where, now));
  nextAir = now + AIR_EVERY[0] + Math.random() * (AIR_EVERY[1] - AIR_EVERY[0]);
}
