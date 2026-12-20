// The road in the status bar: a small cross-section with every agent on it, and word of famous travellers.
import { div, image } from "gpui-kit";
import { h_flex } from "gpui-base";
import { theme, run, window } from "herdr";
import { nameOf, stopAt, troubleOf, duration, groundY, kmFrom, placeOf, routeFor } from "./journey.js";
import { CLASSIC_ROUTE, along, classicD } from "./routes.js";
import { visitsAt, rumourAt } from "./famous.js";
import { feastNews } from "./fete.js";
import { step } from "./world.js";
import { BURST } from "./motion.js";

const ART = "mods/silk-road/art";
const BEAT = 15000;
const ROAD_W = 340, ROAD_H = 16, TOP = 5;
const COLOR = { working: "#e0b050", blocked: "#e8603f", done: "#86c35e", idle: "#9aa3c0" };
const WORD = { working: "on the road", blocked: "needs you", done: "made camp", idle: "resting" };

export function initBar(view, cx) {
  cx.timer.every(BEAT, (cx) => { if (view.bar && window()?.visible) cx.notify(); });
}

export function renderBar(view) {
  const now = Date.now(), t = theme(), { list, trips } = step(view, now);
  const visits = visitsAt(now), feast = feastNews(now);
  // The dots move far less than a pixel a beat, so they step rather than glide, which would redraw the window nonstop.
  const glide = (el) => el;
  // The small road is the classic one; a caravan elsewhere on the network shows at the point of it nearest to where it is.
  const x = (d) => Math.max(0, Math.min(ROAD_W, d * ROAD_W)), y = (d) => TOP + groundY(CLASSIC_ROUTE, d, ROAD_H);
  // An agent waiting for you comes before any news: the one waiting longest, and a click goes to it.
  const worst = list.filter((a) => a.status === "blocked").sort((p, q) => (p.since ?? now) - (q.since ?? now))[0];
  const waiting = list.filter((a) => a.status === "blocked").length;
  const word = worst ? { text: `${nameOf(worst)} needs your word · ${duration(now - (worst.since ?? now))}${waiting > 1 ? ` · ${waiting - 1} more` : ""}`,
    color: t.blocked, bold: true, tip: "Click to go to it.", go: worst }
    : news(now, visits, feast, list, trips, t);
  const dots = [...list].sort((a, b) => (a.status === "blocked") - (b.status === "blocked")).map((a) => {
    const t = trips[a.address], d = t ? classicD(placeOf(t)) : 0, stage = troubleOf(a, now), size = 7 + stage;
    return glide(div().id(`bar-${a.address}`).absolute().left(x(d) - size / 2).top(y(d) - size + 1).w(size).h(size).rounded(99)
      .bg(COLOR[a.status]).border(1).border_color("#141827"))
      // A pulse would repaint the whole window as long as it runs: only for a moment after the agent stops.
      .when(stage > 0 && now - (a.since ?? 0) < BURST, (el) => el.loop("opacity", { from: 0.3, to: 1, period: 1100 - stage * 220 }))
      .tooltip(`${nameOf(a)} · ${WORD[a.status]} · near ${stopAt(t).near}, ${kmFrom(t)}`);
  });
  return h_flex().id("silk-bar").size_full().px(12).gap(10).items_center().justify_end().bg(t.chrome).border_t(1).border_color(t.border)
    .text_size(11.8).cursor_pointer().on_click(() => run("mod.open", { name: "silk-road" }))
    // A bar is never this tall: the mod was given a pane of its own, so it shows the map there.
    .on_size_change((size, cx) => { if (size.height > 120) view.unroll(cx); })
    .child(div().id("silk-word").flex_1().min_w(0).flex().justify_end().tooltip(word.tip)
      .when(!!word.go, (el) => el.on_click((_e, cx) => { cx.stop_propagation(); run("agent.focus", { terminal: word.go.address }); }))
      .child(div().truncate().font_weight(word.bold ? 700 : 400).text_color(word.color).child(word.text)))
    .child(div().relative().w(ROAD_W + 8).h(ROAD_H + TOP + 3).flex_none().rounded(3).border(1).border_color(t.border).bg("#141827").overflow_hidden()
      .child(div().absolute().left(4).top(0).w(ROAD_W).h(ROAD_H + TOP + 1)
        .child(image(`${ART}/profile.png`).absolute().left(0).top(TOP).w(ROAD_W).h(ROAD_H))
        .children(dots)
        .children(visits.map((v) => {
          const star = classicD(along(v.route, v.d));
          return div().id(`bar-famous-${v.slot}`).absolute().left(x(star) - 5).top(y(star) - 13).text_size(11).text_color("#ffd76a")
            .tooltip(`${v.who.name}, near ${v.near}`).child("★");
        }))));
}

// The news while nobody needs you, a line at a time: each traveller of history on the road, a festival, and what the
// road says of them, with word first of any coming the way of your caravans.
function news(now, visits, feast, list, trips, t) {
  const ahead = list.flatMap((a) => {
    const trip = trips[a.address];
    return trip ? routeFor(trip).stops.filter((s) => s.d > trip.d).slice(0, 4).map((s) => s.id) : [];
  });
  const rumour = rumourAt(now, { ahead });
  const lines = [
    ...visits.map((v) => ({ text: `★ ${v.who.name} · ${v.stop ? `at ${v.stop.name}` : `near ${v.near}`}`, color: "#c8962a", bold: true,
      tip: `${v.who.role}, bound for ${v.to}. Click to open the map and hear the tale.` })),
    ...(feast.line ? [{ text: feast.line, color: "#c8708e", bold: false, tip: `${feast.tip} Click to open the map.` }] : []),
    ...(rumour ? [{ text: rumour.text, color: t.dim, bold: false, tip: "Word on the road. Click to open the map." }] : []),
  ];
  return lines.length ? lines[Math.floor(now / 20000) % lines.length] : { text: "The road is quiet", color: t.dim, bold: false, tip: "Click to open the map." };
}
