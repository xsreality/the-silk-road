// Festivals on the map: who gathers where, under which lanterns, and what lights the sky.
import { div, image } from "gpui-kit";
import { SQUARES, SITES, LANDMARKS, VILLAGES, SPRITES } from "./scene.js";
import { PLACE } from "./routes.js";
import { happenings, comingUp } from "./festivals.js";
import { quiet } from "./motion.js";

const ART = "mods/silk-road/art";
const TICK = 4000;
const DECOR = { lanterns: [30, 13], "lanterns-gold": [30, 13], bunting: [34, 11], garland: [34, 11] };
// Down the Yellow River below Lanzhou, where dragon boats race and lanterns float.
const RIVER = [[748, 146], [786, 192]];
// The Sea of Marmara off Constantinople.
const SEA_PATH = [[34, 492], [108, 520]];
const FIREWORKS = ["gold", "red", "green", "blue"];

// Drawn afresh each step of the map rather than glided: see main.js.
const glide = (el) => el;
const png = (name) => `${ART}/${name}.png`;
const svg = (name) => `${ART}/${name}.svg`;

function twoFrames(a, b, period, w, h) {
  if (quiet()) return div().relative().w(w).h(h).flex_none().child(image(a).absolute().top(0).left(0).w(w).h(h));
  return div().relative().w(w).h(h).flex_none()
    .child(image(a).absolute().top(0).left(0).w(w).h(h).loop("opacity", { from: 7, to: -6, period, easing: "linear" }))
    .child(image(b).absolute().top(0).left(0).w(w).h(h).loop("opacity", { from: -6, to: 7, period, easing: "linear" }));
}

const landmark = (key) => LANDMARKS.find((l) => l.key === key);
const village = (key) => VILLAGES.find((v) => v.name === key);
export const placeName = (key) => landmark(key)?.name ?? key;
export const title = (s) => s[0].toUpperCase() + s.slice(1);

// Where a festival gathers: the open ground beside the town, or the street in front of it where there is none.
export function spotOf(key) {
  if (SQUARES[key]) return { x: SQUARES[key][0], y: SQUARES[key][1] };
  const p = PLACE[landmark(key)?.place] ?? village(key) ?? PLACE[key] ?? { x: 0, y: 0 };
  return { x: p.x, y: p.y + 4 };
}

// The town itself: fireworks go up over it.
const anchorOf = (key) => SITES[key] ?? (village(key) ? [village(key).x, village(key).y] : [0, 0]);

// What is going on at each place today: { place, list } for every place with at least one happening.
export function gatherings(now) {
  const byPlace = new Map();
  for (const h of happenings(now)) {
    for (const place of h.at) byPlace.set(place, [...(byPlace.get(place) ?? []), h]);
  }
  return [...byPlace.entries()].map(([place, list]) => ({ place, list }));
}

// Everything festive on the map. `ground` pieces are [y, element] so they sort in with the caravans;
// `glow` goes over the night veil; `sky` over the fog, since fireworks can be seen from far away.
// vis(x, y, margin) says whether a point of the map is near the view: a festival wholly out of it is not built.
export function fete(now, s, zk, night, vis = () => true) {
  const ground = [], glow = [], sky = [];
  const halo = (x, y, r, strength) => glow.push(image(svg("glow")).absolute().left((x - r) * s).top((y - r * 0.9) * s).w(2 * r * s).h(1.8 * r * s)
    .opacity(strength).loop("opacity", { from: strength * 0.6, to: strength, period: 900 }));
  const lit = Math.min(1, night * 1.6);
  // Lanterns, lamps and fires are drawn a second time over the night veil, so that after dark they shine.
  const shine = (el) => { if (lit > 0.05) glow.push(el.opacity(lit)); };
  for (const { place, list } of gatherings(now)) {
    const kit = new Set();
    for (const h of list) {
      for (const piece of h.kit) {
        const [name, when] = piece.split("@");
        // Before the day itself only the decorations go up.
        if (h.eve && !(name in DECOR) && name !== "stalls") continue;
        if (when === "night" && night < 0.35) continue;
        kit.add(name);
      }
    }
    const { x, y } = spotOf(place), id = `fete-${place}`, [ax, ay] = anchorOf(place);
    const water = kit.has("dragonboats") || kit.has("floats") || kit.has("boats") ? (kit.has("boats") ? SEA_PATH : RIVER) : [];
    if (![[x, y], [ax, ay - 74], ...water].some(([px, py]) => vis(px, py, 140))) continue;
    const decor = [...kit].find((k) => k in DECOR);
    if (decor) {
      const [w, h] = DECOR[decor];
      const hang = () => image(svg(decor)).absolute().left((x - w / 2) * s).top((y - 9 - h) * s).w(w * s).h(h * s);
      ground.push([y - 12, hang()]);
      if (decor.startsWith("lanterns")) shine(hang());
      if (decor.startsWith("lanterns") && lit > 0.05) for (const dx of [-12, -6, 0, 6, 12]) halo(x + dx, y - 15, 5, lit * 0.8);
    }
    if (kit.has("stalls")) {
      for (const [dx, k] of [[-21, "a"], [3, (place.length % 2 ? "b" : "c")]]) {
        ground.push([y - 3, image(svg(`stall-${k}`)).absolute().left((x + dx) * s).top((y - 18) * s).w(18 * s).h(15 * s)]);
      }
    }
    if (kit.has("fire")) {
      ground.push([y - 2, image(svg("bonfire")).absolute().left((x - 8) * s).top((y - 18) * s).w(16 * s).h(16 * s)
        .loop("opacity", { from: 0.6, to: 1, period: 480 })]);
      shine(image(svg("bonfire")).absolute().left((x - 8) * s).top((y - 18) * s).w(16 * s).h(16 * s));
      halo(x, y - 8, 22, 0.35 + lit * 0.6);
    }
    if (kit.has("lamps")) {
      ground.push([y + 4, image(svg("lamps")).absolute().left((x - 13) * s).top((y - 2) * s).w(26 * s).h(6 * s)
        .loop("opacity", { from: 0.8, to: 1, period: 700 })]);
      shine(image(svg("lamps")).absolute().left((x - 13) * s).top((y - 2) * s).w(26 * s).h(6 * s));
      if (lit > 0.05) for (const dx of [-10, 0, 10]) halo(x + dx, y + 1, 7, lit * 0.9);
    }
    if (kit.has("crowd")) {
      // They dance in a ring: round the fire if there is one, in front of the stalls if there are any.
      const n = 6, rx = kit.has("fire") ? 13 : 18, ry = 3.5, cy = kit.has("stalls") ? y + 2 : y - 3;
      for (let i = 0; i < n; i++) {
        const a = 2 * Math.PI * (i / n + now / 36000);
        const fx = x + Math.cos(a) * rx, fy = cy + Math.sin(a) * ry;
        const look = i % 3, spr = SPRITES[`folk-${look}`], w = spr.w * s * 0.85, h = spr.h * s * 0.85, face = -Math.sin(a) > 0 ? "-r" : "";
        ground.push([fy, glide(div().id(`${id}-folk-${i}-${zk}`).absolute().left(fx * s - w / 2).top(fy * s - h))
          .child(twoFrames(png(`folk-${look}-a${face}`), png(`folk-${look}-b${face}`), 420, w, h))]);
      }
    }
    if (kit.has("procession")) {
      // A rider and the wedding party walk the street and back.
      const t = (now / 48000) % 1, east = t < 0.5, u = east ? t * 2 : 2 - t * 2, face = east ? "-r" : "";
      const lead = x - 22 + 44 * u;
      [["horse", 0], ["folk-0", 1], ["folk-1", 2], ["folk-2", 3]].forEach(([kind, j]) => {
        const spr = SPRITES[kind], k = kind === "horse" ? 0.62 : 0.85, w = spr.w * s * k, h = spr.h * s * k;
        const px = lead + (east ? -1 : 1) * j * 9;
        ground.push([y - 1, glide(div().id(`${id}-walk-${j}-${zk}`).absolute().left(px * s - w / 2).top((y - 1) * s - h))
          .child(twoFrames(png(`${kind}-a${face}`), png(`${kind}-b${face}`), 520, w, h))]);
      });
    }
    if (kit.has("caravan")) {
      ["camel", "packcamel", "packcamel", "packcamel"].forEach((kind, j) => {
        const spr = SPRITES[kind], w = spr.w * s * 0.68, h = spr.h * s * 0.68;
        ground.push([y - 6 + j, image(png(`${kind}-still`)).absolute().left((x - 24 + j * 15) * s - w / 2).top((y - 6 + j) * s - h).w(w).h(h)]);
      });
    }
    if (kit.has("races")) {
      for (let i = 0; i < 3; i++) {
        const period = 24000 + i * 2000, a = 2 * Math.PI * (now / period + i / 3);
        const hx = x + Math.cos(a) * 24, hy = y - 4 + Math.sin(a) * 5, face = -Math.sin(a) > 0 ? "-r" : "";
        const spr = SPRITES.horse, w = spr.w * s * 0.6, h = spr.h * s * 0.6;
        ground.push([hy, glide(div().id(`${id}-race-${i}-${zk}`).absolute().left(hx * s - w / 2).top(hy * s - h))
          .child(twoFrames(png(`horse-a${face}`), png(`horse-b${face}`), 300, w, h))]);
      }
    }
    if (kit.has("fireworks") && night > 0.35) {
      FIREWORKS.forEach((col, i) => {
        const bx = ax - 66 + i * 44, by = Math.max(14, ay - 74 - ((i * 13) % 3) * 10), size = 23 * s * 1.3, period = 2300 + i * 470;
        sky.push(image(svg(`firework-${col}`)).absolute().left(bx * s - size / 2).top(by * s - size / 2).w(size).h(size)
          .loop("opacity", { from: -2.2, to: 1, period, easing: "ease-in" }));
      });
    }
    if (kit.has("kites")) {
      [["red", -14, -46, 3100], ["blue", 12, -54, 3700]].forEach(([col, dx, dy, period]) => {
        sky.push(image(svg(`kite-${col}`)).absolute().left((x + dx) * s).top((y + dy) * s).w(9 * s).h(16 * s)
          .loop("left", { from: (x + dx) * s, to: (x + dx + 3) * s, period })
          .loop("top", { from: (y + dy) * s, to: (y + dy - 2) * s, period: period * 0.7 }));
      });
    }
    if (kit.has("petals")) {
      const tile = 64 * s, cyc = now / 14000, lap = Math.floor(cyc), t = cyc - lap;
      sky.push(div().absolute().left((x - 40) * s).top((y - 60) * s).w(80 * s).h(64 * s).overflow_hidden()
        .child(glide(div().id(`${id}-petals-${lap}-${zk}`).absolute().left(t * 12 * s).top((t - 1) * tile))
          .children([0, 1].flatMap((ty) => [0, 1].map((tx) => image(svg("petals")).absolute().left((tx - 0.5) * tile).top(ty * tile).w(tile).h(tile))))));
    }
    if (kit.has("dragonboats") || kit.has("floats") || kit.has("boats")) {
      const [[x0, y0], [x1, y1]] = kit.has("boats") ? SEA_PATH : RIVER;
      const n = kit.has("floats") ? 6 : 2, period = kit.has("floats") ? 60000 : kit.has("boats") ? 70000 : 16000;
      for (let i = 0; i < n; i++) {
        const cyc = now / period + i / n, lap = Math.floor(cyc), t = cyc - lap;
        const seen = cyc - lap < TICK / period || t >= 1 ? 0 : 1;
        const bx = x0 + (x1 - x0) * t, by = y0 + (y1 - y0) * t;
        if (kit.has("floats")) {
          ground.push([by, glide(div().id(`${id}-float-${i}-${lap}-${zk}`).absolute().left((bx - 3.5) * s).top((by - 6) * s).opacity(seen))
            .child(image(svg("floatlamp")).w(7 * s).h(6 * s))]);
          if (lit > 0.05) glow.push(glide(div().id(`${id}-floatglow-${i}-${lap}-${zk}`).absolute().left((bx - 7) * s).top((by - 9) * s).opacity(seen * lit))
            .child(image(svg("glow")).w(14 * s).h(12 * s)));
        } else {
          const [file, w, h] = kit.has("boats") ? [`boat${x1 > x0 ? "-r" : ""}`, 24, 20] : [`dragonboat${x1 > x0 ? "-r" : ""}`, 34 * 0.7, 11 * 0.7];
          ground.push([by, glide(div().id(`${id}-boat-${i}-${lap}-${zk}`).absolute().left((bx - w / 2) * s).top((by - h) * s).opacity(seen))
            .child(image(svg(file)).w(w * s).h(h * s).loop("top", { from: 0, to: -0.6 * s, period: 700 }))]);
        }
      }
    }
  }
  return { ground, glow, sky };
}

// One line of festival news: what is on along the road today, and the next feast to come.
export function feastNews(now) {
  const on = new Map();
  for (const { place, list } of gatherings(now)) {
    for (const h of list) if (!h.small && !h.eve) on.set(h.key, [...(on.get(h.key) ?? [h]), place]);
  }
  const today = [...on.values()].map(([h, ...places]) => `${title(h.name)} in ${places.slice(0, 2).map(placeName).join(" and ")}`);
  const next = comingUp(now, 3), when = (n) => (n === 1 ? "tomorrow" : `in ${n} days`);
  const line = [...today, ...next.slice(0, today.length ? 1 : 2).map((h) => `${title(h.name)} ${when(h.inDays)}`)].join(" · ");
  return { line: line ? `✦ ${line}` : "", tip: next.length ? `Coming up: ${next.map((h) => `${title(h.name)} ${when(h.inDays)}`).join(", ")}.` : "" };
}
