// One replay of the day at a given redraw pace, in a process of its own: node --import register.mjs cadence-run.mjs 400 0
import { advance, amend } from "../../journey.js";
import { replay, summary } from "./timeline.mjs";

const [cadence, jitter] = process.argv.slice(2).map(Number), keeper = {};
replay((list, now) => advance(keeper, list, now).alerts, { cadence, jitter, minutes: 120 });
const s = summary(amend(keeper, globalThis.__clock.t, () => false));
console.log(JSON.stringify(Object.fromEntries(Object.entries(s.trips).map(([k, t]) => [k, { km: t.km, lap: t.lap,
  passes: t.log.filter((e) => / pass | turn /.test(e)) }]))));
