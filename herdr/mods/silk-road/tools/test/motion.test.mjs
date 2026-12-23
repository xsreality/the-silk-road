// Motion follows attention: the band is calm while you work, wakes when touched, and the road covers the same ground
// however often anything is drawn.
import { test } from "node:test";
import assert from "node:assert/strict";
import { host } from "herdr";
import { stage, walk, simulate, fire, observe } from "./scene.mjs";
import { execFileSync } from "node:child_process";
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { state as motion } from "../../motion.js";

const MOD = fileURLToPath(new URL("../../", import.meta.url));

const clock = globalThis.__clock;
const loopsOf = (tree, pick = () => true) => [...walk(tree)].filter(pick).reduce((n, el) => n + el.loops.length, 0);
const within = (tree, id) => [...walk(tree)].find((el) => el.elId?.startsWith(id));

test("the working band runs no loops: caravans step between poses, and one that needs you pulses only at first", async () => {
  const { view, scene } = await stage("five", "band");
  view.selected = "t1";
  const tree = view.render();
  assert.equal(loopsOf(tree), 0, "nothing keeps the window repainting");
  // t1 rides at the head of its space's party, with t2 waiting in the wagon behind.
  const poses = (t) => [...walk(within(t, "party-t1-0"))].filter((el) => el.kind === "image" && /camel|horse|monk/.test(el.src ?? "")).map((el) => el.src);
  globalThis.__clock.t += 3000;
  assert.notDeepEqual(poses(view.render()), poses(tree), "a working caravan steps at the next redraw");
  // t2 stops for your word now: it pulses for a moment.
  const t2 = scene.agents.find((a) => a.address === "t2");
  t2.changes = [...t2.changes.filter(([m]) => m <= 0), [(globalThis.__clock.t - Date.UTC(2026, 11, 19, 15)) / 60000, "blocked"]];
  observe(scene, globalThis.__clock.t);
  assert.ok(loopsOf(within(view.render(), "tag-t1")) > 0, "the party's tag pulses for it");
  globalThis.__clock.t += 25000;
  assert.equal(loopsOf(view.render()), 0, "then holds still");
});

test("touching the band wakes it for a minute, then it is calm again", async () => {
  const { view, cx, scene } = await stage("five", "band");
  const calm = loopsOf(view.render());
  view.touch(cx);
  const lively = loopsOf(view.render());
  assert.ok(lively > calm * 5, `lively ${lively} against calm ${calm}`);
  const busy = simulate(view, cx, scene, 40);
  simulate(view, cx, scene, 30);
  const quiet = simulate(view, cx, scene, 60);
  assert.ok(busy.renders > quiet.renders * 3, `${busy.renders} redraws while touched, ${quiet.renders} after`);
});

test("a followed caravan is observed: redraws often, but the sky holds still", async () => {
  const { view, cx, scene } = await stage("five", "band", { camera: "close" });
  view.follow = "t1";
  view.render();
  assert.equal(view.modeNow(clock.t), "observe");
  const r = simulate(view, cx, scene, 30);
  assert.ok(r.renders >= 45, `${r.renders} redraws in 30s`);
});

test("an inactive window redraws the band twice a minute at most", async () => {
  const { view, cx, scene } = await stage("five", "band");
  globalThis.__BENCH.awake = false;
  host.active = false;
  fire(cx);
  const r = simulate(view, cx, scene, 120);
  host.active = true;
  assert.ok(r.renders <= 5, `${r.renders} redraws in two minutes`);
});

test("a band set to keep playing redraws and animates as in front, until the window is hidden", async () => {
  const measure = async (active, unfocused) => {
    const { view, cx, scene } = await stage("five", "band");
    globalThis.__BENCH.awake = false;
    Object.assign(host, { active, options: { ...host.options, unfocused, activity: "lively" } });
    try {
      fire(cx);
      const loops = loopsOf(view.render()), { renders } = simulate(view, cx, scene, 30);
      host.visible = false;
      fire(cx);
      return { loops, renders, hidden: simulate(view, cx, scene, 30).renders };
    } finally {
      const { unfocused: _u, activity: _a, ...options } = host.options;
      Object.assign(host, { active: true, visible: true, options });
      motion.paused = false;
    }
  };
  const front = await measure(true, "pause"), behind = await measure(false, "play"), paused = await measure(false, "pause");
  assert.ok(front.loops > 0 && front.renders > 30);
  assert.equal(behind.renders, front.renders);
  assert.ok(Math.abs(behind.loops - front.loops) < front.loops * 0.05, `${behind.loops} loops behind, ${front.loops} in front`);
  assert.equal(paused.loops, 0);
  assert.ok(paused.renders <= 2, `${paused.renders} redraws while paused`);
  assert.equal(behind.hidden, 0);
});

test("the layout pauses behind other apps unless told to keep playing", () => {
  const { unfocused } = JSON.parse(readFileSync(new URL("../../../../layouts/silk-road.json", import.meta.url), "utf8")).options;
  assert.equal(unfocused.default, "pause");
  assert.deepEqual(unfocused.choices.map((c) => c.value), ["pause", "play"]);
});

test("a still map shows one pose of each sprite, not two", async () => {
  const { view } = await stage("five", "dialog", { camera: "close" });
  motion.still = true;
  const tree = view.render();
  motion.still = false;
  await view.close();
  assert.equal(loopsOf(tree), 0);
  for (const el of walk(tree)) {
    const frames = el.kids.filter((k) => typeof k === "object" && k.kind === "image" && /-(a|b)(-r)?\.(png|svg)$/.test(k.src ?? ""));
    assert.ok(frames.length <= 1, `two poses under one sprite: ${frames.map((f) => f.src)}`);
  }
});

test("the road covers the same ground at any redraw pace", () => {
  const run = (cadence, jitter = 0) => JSON.parse(execFileSync(process.execPath, ["--import", "./tools/test/register.mjs",
    "./tools/test/cadence-run.mjs", String(cadence), String(jitter)], { cwd: MOD, env: { ...process.env, TZ: "UTC" }, encoding: "utf8" }));
  const fast = run(400), slow = run(15000), odd = run(2000, 9000);
  assert.deepEqual(slow, fast);
  assert.deepEqual(odd, fast);
});

test("a lively map blends the two walking poses over multiple native paints without transitions", async () => {
  const { view, cx } = await stage("one", "band");
  fire(cx);
  view.touch(cx);
  const tree = view.render();
  const poses = [...walk(tree)].filter(el => el.kind === "image" && /\/(pack)?(horse|camel|monk)-[ab](-r)?\.png$/.test(el.src));
  assert.ok(poses.length >= 2);
  for (const pose of poses) {
    const [[kind, prop, { from, to, period }]] = pose.loops;
    assert.equal(kind, "loop");
    assert.equal(prop, "opacity");
    assert.ok(Math.max(from, to) >= 1 && Math.min(from, to) <= 0);
    const blend = period / (2 * Math.abs(from - to));
    assert.ok(blend >= 2000 / 30 && blend <= period / 4, `blend lasts ${blend} ms`);
  }
  assert.ok([...walk(tree)].every(el => el.loops.every(([kind]) => kind !== "transition")));
});

test("input between map beats delays the next draw only by the time remaining", async () => {
  const { view, cx, scene } = await stage("one", "band");
  simulate(view, cx, scene, .1);
  view.touch(cx);
  view.render();
  simulate(view, cx, scene, .25);
  view.render();
  assert.equal(simulate(view, cx, scene, .39).renders, 0);
  assert.equal(simulate(view, cx, scene, .01).renders, 1);
});

test("half a minute of Ride Along asks for far fewer pictures than Herdr keeps, so none is blank when its turn comes", async () => {
  // The pictures as Herdr is asked for them, strips and all.
  const whole = function* (el) { if (typeof el === "object" && el) { yield el; for (const k of el.kids) yield* whole(k); } };
  for (const name of ["night", "twenty", "crowd"]) {
    const { view, scene } = await stage(name, "band", { bench: { ride: true } });
    const all = new Set();
    for (let i = 0; i < 220; i++) {
      clock.t += 136;
      observe(scene, clock.t);
      for (const el of whole(view.render())) if (el.kind === "image") all.add(el.src);
    }
    assert.ok([...all].some((src) => src.includes("/ride/strip/walk-")), `${name}: the party walks`);
    assert.ok(all.size < 100, `${name}: ${all.size} pictures, and Herdr keeps 128`);
  }
});
