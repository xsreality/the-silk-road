// One day of the road with copies drawing in the order given: node --import register.mjs order-run.mjs sidebar,band
import { host } from "herdr";
import { Cx, ROLES } from "./scene.mjs";
import { DAY, agentsAt, T0 } from "./timeline.mjs";

const clock = globalThis.__clock, MIN = 60000;

async function day(order) {
  const { default: SilkRoad } = await import("../../main.js");
  const { amend } = await import("../../journey.js");
  const views = order.map((role) => {
    host.props = ROLES[role].props;
    clock.t = T0;
    const view = new SilkRoad();
    view.init(host.props, new Cx());
    view.size = { ...ROLES[role].size };
    view.measured = true;
    return [role, view];
  });
  host.notes.length = 0;
  host.sounds.length = 0;
  for (let t = T0; t <= T0 + 200 * MIN; t += 15000) {
    clock.t = t;
    host.agents = agentsAt(DAY, (t - T0) / MIN);
    host.terminals = host.agents.map((a) => ({ address: a.address, state: "live", status: a.status }));
    for (const [role, view] of views) {
      host.props = ROLES[role].props;
      view.render();
    }
  }
  const road = amend({}, clock.t, () => false);
  return {
    storms: host.notes.filter((n) => /has waited/.test(n.title)).map((n) => n.title),
    sounds: host.sounds.length,
    trades: Object.values(road.trips).map((t) => t.log.filter((e) => e.kind === "trade").length),
    km: Object.fromEntries(Object.entries(road.trips).map(([k, t]) => [k, Math.round(t.km)])),
  };
}

console.log(JSON.stringify(await day(process.argv[2].split(","))));
