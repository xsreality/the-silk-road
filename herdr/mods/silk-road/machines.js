// The other computers Herdr reaches, and where each stands on the map. Every copy of the mod shares what is known here.
import { hc, machines, spaces, terminals, window } from "herdr";
import { PLACES } from "./scene.js";
import { TOWER_SITES } from "./beacons.js";
import { hash } from "./routes.js";

// Herdr's own sidebar asks as often.
const ASK = 15000;
const TOWNS = PLACES.filter((p) => (p.kind === "city" || p.kind === "town") && !p.home).map((p) => p.id);

let known = [], askedAt = -Infinity, heard = "", turn = 0;

// The machine an address, space or pane belongs to, null for this computer.
export const machineOf = (address) => {
  const cut = String(address ?? "").indexOf("/");
  return cut < 0 ? null : address.slice(0, cut);
};

// Only `hc` knows that a machine needs a login, and since when one has been silent. Asked every 15 seconds while the
// window can be seen, and at once when Herdr gains or loses a machine.
export function ask(now, cx, changed) {
  if (!window()?.visible) return;
  const news = JSON.stringify(machines());
  if (now - askedAt < ASK && news === heard) return;
  askedAt = now;
  heard = news;
  const mine = ++turn;
  cx.spawn(async () => {
    try {
      const r = await hc(["machine", "ls", "--json"]);
      if (r.code !== 0 || mine !== turn) return;
      const next = JSON.parse(r.stdout).machines ?? [], same = JSON.stringify(next) === JSON.stringify(known);
      known = next;
      if (!same) changed();
    } catch { /* without hc, what Herdr itself tells is enough */ }
  });
}

// Every other machine by name: those added, and any with a space or a helper. A temporary one is an agent's sandbox.
export function others() {
  const temporary = new Set(known.filter((m) => m.temporary).map((m) => m.name));
  const names = new Set([...known.map((m) => m.name), ...machines().map((m) => m.name), ...spaces().map((s) => s.machine),
    ...terminals().filter((k) => k.state === "live").map((k) => machineOf(k.address))]);
  return [...names].filter((n) => n && !temporary.has(n)).sort();
}

// How a machine is: "lit" (connected), "login", "calling" (on its way) or "cold", and since when it has been silent.
export function stateOf(name) {
  const m = known.find((x) => x.name === name), layout = machines().find((x) => x.name === name)?.layout;
  // Herdr's own word comes at once, while hc was last asked some seconds ago.
  if (layout === "ready" || (!layout && (!m || m.state === "connected"))) return { state: "lit", since: null };
  if (m?.state === "needs_login") return { state: "login", since: m.since_ms ?? null };
  if (layout === "loading" || m?.state === "connecting") return { state: "calling", since: null };
  return { state: "cold", since: m?.state === "unreachable" ? m.since_ms ?? null : null };
}

// How long a machine has been silent, as said in the sidebar: "no word for 4 min".
export function silence(since, now) {
  const m = since == null ? 0 : Math.floor((now - since) / 60000);
  if (m < 1) return "no word";
  if (m < 60) return `no word for ${m} min`;
  const h = Math.floor(m / 60), d = Math.floor(h / 24);
  return h < 24 ? `no word for ${h} h` : `no word for ${d} day${d > 1 ? "s" : ""}`;
}

// The town where each machine's tower stands, worked out from its name so that every copy agrees. When a tower stands
// there already, or so near that the two would touch, the later name takes the next free town.
const ROOM = 62;
export function towersOf(names) {
  const taken = new Set(), at = new Map();
  const near = (a, b) => Math.hypot(TOWER_SITES[a][0] - TOWER_SITES[b][0], TOWER_SITES[a][1] - TOWER_SITES[b][1]) < ROOM;
  for (const name of [...names].sort()) {
    const from = hash(name) % TOWNS.length, free = [...TOWNS.slice(from), ...TOWNS.slice(0, from)].filter((t) => !taken.has(t));
    const town = free.find((t) => ![...taken].some((o) => near(t, o))) ?? free[0];
    taken.add(town);
    at.set(name, town);
  }
  return at;
}
