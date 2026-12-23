// Fixed scenes for measuring and comparing what the mod draws: who is on the road, when, and from where it is seen.
// Import after register.mjs. Each scene is built in a fresh process (see measure.mjs), since the mod keeps
// module-level state.
import { host } from "herdr";
import { stats } from "gpui-kit";
import { existsSync } from "node:fs";
import { PAD, STRIPS } from "../../ride-strips.js";

const clock = globalThis.__clock;
const MIN = 60000;
export const BASE = Date.UTC(2026, 11, 19, 15, 0, 0);

// An agent: its address, space and status changes as [minutes from the scene's time, status].
const SPACES = [["spA", "atlas"], ["spB", "billing"], ["spC", "compiler"], ["spD", "docs"]];
function agent(i, space, changes, extra = {}) {
  return { address: `t${i}`, pane: `p${i}`, space: SPACES[space][0], space_name: SPACES[space][1], tab: `tb${i}`, tab_index: 1,
    tab_name: `task-${i}`, app: "claude-code", program: { key: "claude", name: "Claude Code", agent: true }, title: `task-${i}`,
    pane_name: null, pinned: false, focused: false, changes, ...extra };
}
const helper = (i, parent) => ({ address: `h${i}`, parent, state: "live", status: "working", name: `helper-${i}`,
  program: { key: "claude", name: "Claude Code" } });

const FIVE = [
  agent(1, 0, [[-40, "working"]]),
  agent(2, 0, [[-50, "working"], [-15, "blocked"]]),
  agent(3, 1, [[-30, "working"], [-10, "done"]]),
  agent(4, 1, [[-25, "working"], [-5, "idle"]]),
  agent(5, 2, [[-12, "working"]]),
];
const TWENTY = Array.from({ length: 20 }, (_, i) => {
  const kind = i % 5, start = -15 - ((i * 7) % 45);
  const changes = kind === 0 ? [[start, "working"]] : kind === 1 ? [[start, "working"], [-11 - (i % 3) * 10, "blocked"]]
    : kind === 2 ? [[start, "working"], [-4, "done"]] : kind === 3 ? [[start, "working"], [-3, "idle"]] : [[-2 - (i % 4), "working"]];
  return agent(i + 1, i % 4, changes);
});

// Cameras: [zoom, x, y] in map pixels, as tools/cpu_check.py opens the map.
export const CAMERAS = {
  whole: [1, 1450, 530], close: [2.6, 1980, 800], west: [1.6, 700, 560], city: [4, 1180, 560], desert: [2.6, 2200, 520],
  north: [4, 1450, 0], south: [4, 1700, 1063], east: [4, 2900, 600], westEdge: [4, 0, 500],
};

export const SCENES = {
  empty: { agents: [] },
  one: { agents: [agent(1, 0, [[-20, "working"]])] },
  five: { agents: FIVE, helpers: [helper(1, "t5"), helper(2, "t5")] },
  twenty: { agents: TWENTY, helpers: [helper(1, "t1"), helper(2, "t1"), helper(3, "t6"), helper(4, "t11")] },
  night: { agents: FIVE, at: Date.UTC(2026, 11, 19, 23, 30) },
  festival: { agents: FIVE, at: Date.UTC(2026, 11, 25, 12, 0) },
  fresh: { agents: [agent(1, 0, [[-5, "idle"]])] },
  resting: { agents: [agent(1, 0, [[-30, "working"], [-20, "done"]]), agent(2, 1, [[-40, "working"], [-25, "idle"]])] },
  // One space's large party: nine at work, one waiting, two resting, and one whose terminal reports an error.
  crowd: { agents: [
    ...Array.from({ length: 9 }, (_, i) => agent(i + 1, 0, [[-60 + i, "working"]])),
    agent(10, 0, [[-60, "working"], [-8, "blocked"]]),
    agent(11, 0, [[-60, "working"], [-20, "done"]]),
    agent(12, 0, [[-60, "working"], [-30, "idle"]]),
    agent(13, 0, [[-60, "working"], [-9, "blocked"]], { terminal: "error" }),
  ] },
  // An expedition just setting out from home: one at work, one already waiting for you.
  start: { agents: [agent(1, 3, [[0, "working"]]), agent(2, 3, [[0, "blocked"]])] },
};

// How each copy of the mod is laid out, and how big it is in the window.
export const ROLES = {
  band: { props: { role: "map" }, size: { width: 1728, height: 420 } },
  sidebar: { props: { role: "caravanserai" }, size: { width: 300, height: 630 } },
  dialog: { props: { overlay: "ov1" }, size: { width: 1624, height: 997 } },
  bar: { props: {}, size: { width: 600, height: 28 } },
};

export function statusAt(a, t) {
  let status = null, since = null;
  for (const [m, s] of a.changes) if (BASE + m * MIN <= t) { status = s; since = BASE + m * MIN; }
  return status && { ...a, status, since, seq: Math.round(since / 1000) };
}

export function observe(scene, t) {
  const shift = (scene.at ?? BASE) - BASE;
  host.agents = scene.agents.map((a) => statusAt(a, t - shift)).filter(Boolean).map(({ changes, ...a }) => a);
  host.terminals = [...host.agents.map((a) => ({ address: a.address, state: "live", status: a.terminal ?? a.status })), ...(scene.helpers ?? [])];
  host.spaces = SPACES.map(([id, name], i) => ({ id, name, index: i + 1, active: i === 0, tabs: [] }));
}

// The times at which anything in the scene changes, so its history is lived through before it is measured.
export function steps(scene) {
  const shift = (scene.at ?? BASE) - BASE, out = new Set([scene.at ?? BASE]);
  for (const a of scene.agents) for (const [m] of a.changes) out.add(BASE + shift + m * MIN);
  return [...out].sort((a, b) => a - b);
}

export class Cx {
  constructor() { this.tasks = []; this.notified = 0; }
  focus_handle() { return { focus() {} }; }
  notify() { this.notified++; }
  stop_propagation() {}
  spawn(fn) { return this.spawned = fn(this); }
  get timer() {
    const add = (ms, fn, every) => {
      const task = { ms, fn, every, due: clock.t + ms, done: false, cancel() { this.done = true; }, is_done() { return this.done; } };
      this.tasks.push(task);
      return task;
    };
    return { every: (ms, fn) => add(ms, fn, true), after: (ms, fn) => add(ms, fn, false) };
  }
}

// Runs a copy's timers that are due by now, as Herdr would. Returns how many ran.
export function fire(cx) {
  let ran = 0;
  for (let guard = 0; guard < 100; guard++) {
    const due = cx.tasks.filter((t) => !t.done && t.due <= clock.t);
    if (!due.length) break;
    for (const t of due) {
      t.fn(cx);
      ran++;
      if (t.every) t.due = clock.t + t.ms; else t.done = true;
    }
  }
  return ran;
}

// A scaled picture is drawn in a box that trims its edges by up to a unit. It is seen here as the picture alone.
const untrimmed = (el) => {
  const [kid] = el?.kids ?? [], s = kid?.style, by = el?.style;
  if (el?.kids?.length !== 1 || !by.overflow_hidden || !/\/ride\/.*\.png$/.test(kid.src ?? "")) return el;
  if (s.left > 0 || s.top > 0 || s.w - by.w > 12 || s.h - by.h > 12) return el;
  return { ...kid, style: { ...s, left: by.left + s.left, top: by.top + s.top, opacity: by.opacity ?? s.opacity } };
};

// A walker's pose is cut out of a strip of them all (ride-strips.js). It is seen here as the one picture it shows.
export function alone(el) {
  const strip = el?.kind === "div" && el.kids.length === 1 && el.kids[0].src?.match(/^(.*\/ride\/)strip\/(.+?)(-l)?\.png$/);
  if (!strip) return untrimmed(el);
  const [, dir, name, l = ""] = strip, { left, top, w, h } = el.kids[0].style, [count, cw, ch, still] = STRIPS[name + l];
  const k = w / ((count + still) * (cw + 2 * PAD)), n = Math.round(-left / k - PAD) / (cw + 2 * PAD), row = Math.round((-top - (h - 2*(ch + 2*PAD)*k)/2) / k - PAD) / (ch + 2 * PAD);
  if (!Number.isInteger(n) || n < 0 || n >= count + still || (row !== 0 && row !== 1)) throw new Error(`${name}${l}: no pose at ${n}, ${row}`);
  return { ...el, kind: "image", src: `${dir}${row ? "shade/" : ""}${name}-${n === count ? "still" : n}${l}.png`, style: el.style, kids: [], loops: el.loops, handlers: el.handlers };
}

// The left edges on screen of the pictures that match.
export const lefts = (whole, re, x = 0) => {
  const el = alone(whole);
  const at = x + (typeof el.style?.left === "number" ? el.style.left : 0);
  return [...re.test(el.src ?? "") ? [at] : [], ...(el.kids ?? []).flatMap((k) => lefts(k, re, at))];
};

// Whether a picture is there to be drawn, by its place in the mod: a file, or a pose in a strip.
export function hasArt(path) {
  const pose = path.match(/^art\/ride\/(?:shade\/)?(.+)-(\d+|still)(-l)?\.png$/), strip = pose && STRIPS[pose[1] + (pose[3] ?? "")];
  if (strip && !(pose[2] === "still" ? strip[3] : Number(pose[2]) < strip[0])) return false;
  return existsSync(new URL(`../../${strip ? `art/ride/strip/${pose[1]}${pose[3] ?? ""}.png` : path}`, import.meta.url));
}

// Every element of a rendered tree, depth first.
export function* walk(el) {
  if (!el || typeof el !== "object") return;
  el = alone(el);
  yield el;
  for (const k of el.kids) yield* walk(k);
}

export function count(tree) {
  let nodes = 0, loops = 0;
  for (const el of walk(tree)) { nodes++; loops += el.loops.filter(([kind]) => kind === "loop").length; }
  return { nodes, loops };
}

// The tree as text, without what lies wholly outside the map's frame: what can be seen. Positions are summed down
// absolutely placed elements from the map; a subtree whose known extent misses the frame is left out.
export function visible(tree) {
  const out = [];
  const box = (el, x, y) => {
    const s = el.style, X = x + (typeof s.left === "number" ? s.left : 0), Y = y + (typeof s.top === "number" ? s.top : 0);
    const spread = (prop) => el.loops.filter(([, p]) => p === prop).flatMap(([, , q]) => [q.from, q.to]);
    const xs = [X, ...spread("left").map((v) => x + v)], ys = [Y, ...spread("top").map((v) => y + v)];
    const w = typeof s.w === "number" ? s.w : 0, h = typeof s.h === "number" ? s.h : 0;
    return { X, Y, rect: [Math.min(...xs), Math.min(...ys), Math.max(...xs) + w, Math.max(...ys) + h] };
  };
  const extent = (el, x, y) => {
    const { X, Y, rect } = box(el, x, y);
    for (const k of el.kids) {
      if (typeof k !== "object") continue;
      const r = extent(k, X, Y);
      rect[0] = Math.min(rect[0], r[0]); rect[1] = Math.min(rect[1], r[1]); rect[2] = Math.max(rect[2], r[2]); rect[3] = Math.max(rect[3], r[3]);
    }
    return rect;
  };
  let frame = null;
  const line = (el, depth, x, y) => {
    if (typeof el !== "object") { out.push(`${"  ".repeat(depth)}"${el}"`); return; }
    if (el.elId === "map") { frame = [0, 0, el.style.w, el.style.h]; x = 0; y = 0; }
    if (frame && el.elId !== "map") {
      const r = extent(el, x, y);
      if (r[2] < frame[0] || r[0] > frame[2] || r[3] < frame[1] || r[1] > frame[3]) return;
    }
    const { X, Y } = box(el, x, y);
    const style = Object.entries(el.style).filter(([k]) => k !== "left" && k !== "top").map(([k, v]) => `${k}=${typeof v === "number" ? v.toFixed(2) : v}`).join(" ");
    const id = el.elId?.replace(/-\d+(\.\d+)?-\d+-[01]\b/, "") ?? "";
    out.push(`${"  ".repeat(depth)}${el.kind}${id ? `#${id}` : ""}${el.src ? ` ${el.src}` : ""} @${X.toFixed(1)},${Y.toFixed(1)} ${style}${el.loops.length ? ` loops=${JSON.stringify(el.loops)}` : ""}`);
    for (const k of el.kids) line(k, depth + 1, X, Y);
  };
  line(tree, 0, 0, 0);
  return out.join("\n");
}

// Builds a scene in one role and lives through its history. Returns the view and what it needs to render again.
export async function stage(sceneName, roleName, { camera, bench = {} } = {}) {
  const scene = SCENES[sceneName], role = ROLES[roleName];
  const [zoom, x, y] = CAMERAS[camera ?? "whole"];
  const settings = { awake: true, ride: false, ...(roleName === "band" || roleName === "dialog" ? { zoom, x, y, band: roleName === "band" } : {}), ...bench };
  const BENCH = (globalThis.__BENCH ??= {});
  for (const k of Object.keys(BENCH)) delete BENCH[k];
  Object.assign(BENCH, settings);
  host.props = role.props;
  const { default: SilkRoad } = await import("../../main.js");
  const times = steps(scene);
  clock.t = times[0];
  observe(scene, clock.t);
  const view = new SilkRoad();
  const cx = new Cx();
  view.init(role.props, cx);
  view.size = { ...role.size };
  view.measured = true;
  for (const t of times) {
    clock.t = t;
    observe(scene, t);
    view.render();
  }
  for (const task of cx.tasks) task.due = clock.t + task.ms;
  return { view, cx, scene, role };
}

// Renders n times, a STEP apart, and reports what each render costs on average.
export function measureRenders(view, scene, n = 5, every = 400) {
  const before = { built: stats.constructed, writes: localStorage.writes, bytes: localStorage.bytes };
  let tree = null, ms = 0;
  const start = clock.t;
  for (let i = 0; i < n; i++) {
    clock.t = start + i * every;
    observe(scene, clock.t);
    const t0 = performance.now();
    tree = view.render();
    ms += performance.now() - t0;
  }
  const { nodes, loops } = count(tree);
  return {
    built: Math.round((stats.constructed - before.built) / n), nodes, loops, ms: +(ms / n).toFixed(2),
    writes: +((localStorage.writes - before.writes) / n).toFixed(2), bytes: Math.round((localStorage.bytes - before.bytes) / n), tree,
  };
}

// Runs the copy's timers for a while, as Herdr would, and counts the wakeups and the renders they ask for.
// `others`: more copies to run alongside, as [view, cx, props]; only the first copy's wakeups and renders are counted.
export function simulate(view, cx, scene, seconds, others = []) {
  const end = clock.t + seconds * 1000, props = host.props;
  const copies = [[view, cx, props], ...others];
  let wakeups = 0, renders = 0;
  while (true) {
    const live = copies.flatMap(([v, c, p]) => c.tasks.filter((t) => !t.done).map((t) => [t, v, c, p]));
    if (!live.length) break;
    const [next, v, c, p] = live.reduce((a, b) => (b[0].due < a[0].due ? b : a));
    if (next.due > end) break;
    clock.t = next.due;
    observe(scene, clock.t);
    host.props = p;
    const asked = c.notified;
    next.fn(c);
    if (next.every) next.due = clock.t + next.ms; else next.done = true;
    if (c.notified > asked) v.render();
    if (c === cx) { wakeups++; if (c.notified > asked) renders++; }
  }
  host.props = props;
  clock.t = end;
  return { wakeups, renders, perMinute: { wakeups: +((wakeups * 60) / seconds).toFixed(1), renders: +((renders * 60) / seconds).toFixed(1) } };
}
