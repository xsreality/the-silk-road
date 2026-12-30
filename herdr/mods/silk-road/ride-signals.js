// What Ride Along shows of other machines and spaces: beacon towers beside the road while the party has helpers on
// another machine, their fires when there is word from it, red smoke over the horizon where another space needs you, and
// mist while the party's own machine is out of reach.
import { hash } from "./encounters.js";
import { horizonOf, WATERSIDE } from "./ride.js";
import { FIRE, SMOKE, TOWER } from "./ride-signals-art.js";
import { RUN } from "./news.js";

// Two lines of towers: near ones in the fields, small ones far off, which pass at a share of the fields' pace.
const LINES = [{ depth: "far", every: 34, share: .3, size: .36 }, { depth: "field", every: 19, share: 1, size: .95 }];
// How long a tower's fire takes to catch.
const CATCH = 350;

export function prepare(scene) {
  const { signals, span, km, unitsPerKm, mapPerKm, fieldKm, route, here, season } = scene, out = scene.watch = { far: [], field: [] };
  if (!signals?.towers || scene.sea) return;
  for (const { depth, every: gap, share, size } of LINES) {
    const every = depth === "far" ? gap : fieldKm(gap), reach = span*.6 / (depth === "far" ? mapPerKm*share : unitsPerKm);
    for (let k = Math.floor((km - reach) / every); k*every < km + reach; k++) {
      const roll = hash(`watch:${route.key}:${gap}:${k}`), delta = (k + (roll % 100)/400)*every - km, ground = scene.groundAt(delta);
      const x = depth === "far" ? scene.farX(delta, share) : scene.groundX(delta), w = TOWER.w*size, h = TOWER.h*size;
      if (x < -w || x > span + w || km + delta < 0 || km + delta > route.km || WATERSIDE.has(ground) || scene.overRiver(delta)) continue;
      if (depth === "field" && [here.site, here.crossing].some((s) => s && Math.abs(s.delta - delta) < fieldKm(7))) continue;
      const foot = depth === "far" ? horizonOf(ground) + 3 : 113 + (roll >>> 7) % 5;
      out[depth].push({ x: x - w/2, y: foot - h, w, h, size, roll, snowy: season === "winter" && scene.landAt(delta).biome === "snow" });
    }
  }
}

const frame = (scene, rate, n, roll = 0) => (scene.still ? 0 : Math.floor(scene.clock*rate + roll) % n);

function towers(scene, depth) {
  const { tile, light, night, span, signals } = scene, word = signals?.fire;
  for (const t of scene.watch[depth]) {
    tile(`ride/watch-tower${t.snowy ? "-snow" : ""}`, t.x, t.y, t.w, t.h);
    light("ride/watch-tower-lit", t.x, t.y, t.w, t.h, night);
    if (!word) continue;
    const x = t.x + TOWER.fx*t.size, y = t.y + TOWER.fy*t.size, way = Math.max(0, Math.min(1, signals.ahead ? 1 - x/span : x/span));
    const on = scene.still ? CATCH : word.since - way*(RUN - CATCH);
    if (on < 0) continue;
    // It flares as it catches, then settles.
    const caught = Math.min(1, on/CATCH), flare = 1 + .5*Math.max(0, 1 - on/900), kind = word.urgent ? "alarm" : "fire";
    const k = .42*t.size*flare*(.5 + .5*caught), r = 46*t.size*flare;
    if (night < .8) {
      const s = 1.15*t.size;
      tile(`ride/watch-smoke-pale-${frame(scene, 5, SMOKE.n, t.roll)}`, x - SMOKE.ax*s, y - 8*t.size - SMOKE.h*s, SMOKE.w*s, SMOKE.h*s, .75*caught*(1 - night));
    }
    light(`ride/watch-glow-${kind}`, x - r, y - 8*t.size - r, 2*r, 2*r, caught*(.45 + .55*night));
    light(`ride/watch-${kind}-${frame(scene, 6, FIRE.n, t.roll)}`, x - FIRE.ax*k, y + 2*t.size - FIRE.h*k, FIRE.w*k, FIRE.h*k, caught);
  }
}

// The row where the smoke of another party rises, just behind the horizon.
export const smokeFoot = (scene) => (scene.sea ? 104 : horizonOf(scene.groundAt(0)) + 2);

export function far(scene) {
  for (const s of scene.signals?.smokes ?? []) {
    const foot = smokeFoot(scene), x = s.at/scene.scale, k = 1.2;
    scene.light("ride/watch-glow-alarm", x - 24, foot - 26, 48, 48, .5 + .5*scene.night);
    // The smoke glows from its own fire, so the night takes only part of its red.
    scene.light(`ride/watch-smoke-red-${frame(scene, 4, SMOKE.n, hash(s.id))}`, x - SMOKE.ax*k, foot - SMOKE.h*k, SMOKE.w*k, SMOKE.h*k, 1 - .2*scene.night);
  }
  towers(scene, "far");
}
export const field = (scene) => towers(scene, "field");

export function near(scene) {
  if (!scene.signals?.lost) return;
  scene.veil("#cfd2dc", .34);
  for (const [y, h, pace, alpha] of [[60, 60, 5, .75], [98, 56, -8, .9], [128, 60, 12, .8]]) {
    const w = 768*h/44, slide = ((scene.still ? 0 : scene.clock*pace) % w + w) % w;
    for (let x = -slide; x < scene.span; x += w) scene.tile("ride/wx-mist", x, y, w, h, alpha, null, h/44);
  }
}
