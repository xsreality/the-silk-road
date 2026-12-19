// Replays a fixed timeline of agent observations through the road's bookkeeping, as the views would, and reports
// what came of it: where each caravan is, what the chronicle and journals say, and every alert raised.
import { host } from "herdr";

const clock = globalThis.__clock, MIN = 60000;
export const T0 = Date.UTC(2026, 11, 19, 8, 0, 0);

// [minute, address, status | null (gone), space]
export const DAY = [
  [0, "t1", "working", "spA"], [0, "t2", "working", "spA"], [5, "t3", "working", "spB"],
  [20, "t2", "blocked", "spA"], [40, "t4", "working", "spB"], [58, "t2", "working", "spA"],
  [70, "t1", "done", "spA"], [75, "t5", "working", "spC"], [90, "t3", "idle", "spB"], [95, "t6", "working", "spA"],
  [100, "t5", "blocked", "spC"], [120, "t4", null, "spB"], [140, "t5", "working", "spC"], [150, "t1", "working", "spA"],
  [170, "t6", "done", "spA"], [180, "t2", "done", "spA"],
];

export function agentsAt(timeline, minute) {
  const now = new Map();
  for (const [m, address, status, space] of timeline) {
    if (m > minute) break;
    if (status == null) now.delete(address);
    else now.set(address, { address, pane: `p-${address}`, space, space_name: space, tab: "tb", tab_index: 1, tab_name: address,
      status, since: T0 + m * MIN, title: address, pane_name: `caravan ${address}`, program: { key: "claude", name: "Claude Code" }, seq: m });
  }
  return [...now.values()];
}

// Calls update(list, now) every `cadence` ms from T0 to `minutes` later, and collects the alerts it returns.
export function replay(update, { timeline = DAY, minutes = 200, cadence = 15000, jitter = 0 } = {}) {
  const alerts = [], end = T0 + minutes * MIN;
  let i = 0;
  // Every pace ends with a look at the same last moment.
  for (let t = T0; t <= end; t = t === end ? Infinity : Math.min(end, t + cadence + (jitter ? ((i++ * 7919) % jitter) : 0))) {
    clock.t = t;
    const list = agentsAt(timeline, (t - T0) / MIN);
    host.agents = list;
    for (const al of update(list, t) ?? []) alerts.push({ at: t, name: al.name, near: al.near, storm: al.storm });
  }
  return alerts;
}

// The parts of the record that must not change when the bookkeeping is reorganised.
export function summary(road) {
  const round = (x) => Math.round(x * 1000) / 1000;
  return {
    trips: Object.fromEntries(Object.entries(road.trips).map(([k, t]) => [k, {
      km: round(t.km), lap: t.lap, d: round(t.d), worked: t.worked, waited: t.waited, home: t.home, path: t.path.join(">"),
      cargo: t.cargo ?? null, log: t.log.map((e) => `${e.at - T0} ${e.kind} ${e.text}`),
    }])),
    events: road.events.map((e) => `${e.at - T0} ${e.status} ${e.place} | ${e.text}`),
    fog: Object.keys(road.fog).length,
  };
}
