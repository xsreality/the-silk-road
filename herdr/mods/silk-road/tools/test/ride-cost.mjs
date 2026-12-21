#!/usr/bin/env node
// Fixed Ride Along scenes under Node. Median CPU time to build the scene, excluding native layout and paint.
//   node --import ./tools/test/register.mjs tools/test/ride-cost.mjs
import { walk } from "./scene.mjs";
import { rideAlong, FRAME, CAMP_FRAME } from "../../ride.js";

const NOW = Date.UTC(2026, 11, 21, 12), HOUR = 3600000;
const sky = (hour, night = 0, dusk = 0) => ({ hour, dawn: 0, dusk, night, moon: 4, moonlight: 1 });
const crew = ["ana", "bo", "cy", "di", "ed"].map((address, i) => ({ address, name: address, kind: i % 2 ? "horse" : "camel",
  role: i < 3 ? "scout" : "resting", status: i < 3 ? "working" : "idle", since: NOW - 600000 }));
const party = (working) => ({ name: "atlas", stage: working ? "moving" : "settled", working: working ? 3 : 0,
  members: crew.map((m) => working ? m : { ...m, role: "resting", status: "idle" }) });
const CASES = {
  "steppe/day": { trip: { path: ["tus", "nishapur"], d: .5 }, sky: sky(12) },
  "steppe/night": { trip: { path: ["tus", "nishapur"], d: .5 }, sky: sky(23, 1) },
  "desert/dusk": { trip: { path: ["dunhuang", "turpan"], d: .5 }, sky: sky(18, .3, .8) },
  "city/samarkand": { trip: { path: ["bukhara", "samarkand"], d: .97 }, sky: sky(12) },
  "mountain/snow": { trip: { path: ["kashgar", "tashrabat"], d: .5 }, sky: sky(12), season: "winter" },
  "party/moving": { trip: { path: ["tus", "nishapur"], d: .5 }, sky: sky(12), party: party(true) },
  "party/camp": { trip: { path: ["tus", "nishapur"], d: .5 }, sky: sky(22, 1), party: party(false) },
};
const rows = [];
for (const [name, c] of Object.entries(CASES)) {
  const interval = c.party?.working === 0 ? CAMP_FRAME : FRAME;
  const args = (i) => ({ trip: c.trip, agent: { address: "ana", status: c.party ? (c.party.working ? "working" : "idle") : "working" },
    name: "ana", kind: "camel", season: c.season ?? "summer", sky: c.sky, width: 1584, height: 390, elapsed: 2600 + i*interval,
    now: NOW + i*interval, party: c.party ?? null });
  let count = 0;
  for (const el of walk(rideAlong(args(0)))) count++;
  const N = Math.round(30000 / interval);
  for (let i = 0; i < N; i++) rideAlong(args(i));
  const trials = [];
  for (let trial = 0; trial < 5; trial++) {
    const cpu = process.cpuUsage();
    for (let i = 0; i < N; i++) rideAlong(args(i));
    const { user, system } = process.cpuUsage(cpu);
    trials.push((user + system) / 1000 / N);
  }
  const ms = trials.sort((a, b) => a - b)[2];
  rows.push({ name, elements: count, interval, "CPU ms/frame": +ms.toFixed(3), "CPU ms/s": +(ms * 1000 / interval).toFixed(2) });
}
console.table(rows);
