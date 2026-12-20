// The pages of the expeditions: who needs your word, the letters of the road, an expedition setting out, and the
// Book of Roads with its passport. `view` is the copy of the map drawing them (main.js).
import { div } from "gpui-kit";
import { v_flex, h_flex } from "gpui-base";
import { run, spaces } from "herdr";
import { SERIF, GOLD, BRONZE, TEXT, DIM, PARCH, INK, HEAD, SEAL, QUILL, dot, panel, button } from "./palette.js";
import { PLACE, routeOf } from "./routes.js";
import { PLACES, KM_PER_HOUR } from "./scene.js";
import { ITINERARIES, LETTERS, FACTS, SOURCES, CARGO, DEPARTURE } from "./itineraries.js";
import { PACES } from "./ledger.js";
import { tripOf } from "./expedition.js";
import { newOn } from "./explore.js";
import { REGIONS } from "./regions.js";
import { FAMOUS, hintOf } from "./famous.js";
import { WORDS } from "./companions.js";
import { duration, kms, stopAt, troubleOf } from "./journey.js";
import { choose } from "./world.js";
import { option } from "./sounds.js";

const RED = "#e8603f", WAIT = "#f08a70";
const FINDABLE = PLACES.filter((p) => p.kind !== "edge").length;
const PACE_NAMES = { express: "Express", caravan: "Caravan", traveller: "Traveller", expedition: "Expedition", pilgrimage: "Pilgrimage" };
const name = (id) => PLACE[id]?.name ?? id;
const small = (text, color = DIM) => div().font_family(SERIF).italic().text_size(11).text_color(color).child(text);

export const expeditionOf = (book, space) => {
  const id = book?.ledger?.spaces[space]?.expedition;
  return id ? book.ledger.expeditions[id] : null;
};
export const departed = (e) => e.km > e.start || e.legs > 0;

// Where an expedition is, in a few words: near a place, bound for another, and at what pace.
export function whereabouts(book, e) {
  const t = tripOf(e), here = stopAt(t), bound = name(e.path.at(-1)), pace = PACE_NAMES[book.ledger.settings.pace];
  if (!departed(e)) return `At ${name(e.home)}, ready to set out · ${pace} pace`;
  const chapter = e.itinerary ? ` · ${ITINERARIES[e.itinerary.id].title}` : e.journey?.mode === "discover" && !e.journey.home ? " · somewhere new" : "";
  return `Near ${here.near}, bound for ${bound}${chapter} · ${pace} pace`;
}

// Agents waiting for you, and agents whose work failed, oldest first: who, how long, where, and a button that goes
// to it. It stays whether or not anyone is working.
export function attention(view, list, now) {
  const failed = (a) => a.status !== "working" && !!view.errors?.has(a.address);
  const waiting = list.filter((a) => a.status === "blocked" || failed(a)).sort((a, b) => (a.since ?? now) - (b.since ?? now));
  if (!waiting.length) return null;
  const rows = waiting.map((a) => {
    const trip = view.trips[a.address], stage = troubleOf(a, now), error = failed(a);
    return h_flex().id(`wait-${a.address}`).items_center().gap(8).px(8).py(5).rounded(3).bg(error ? "#241418" : stage >= 3 ? "#5a1c12" : "#3a1d16")
      .border(1).border_color(error ? "#8a2a3a" : RED)
      .child(div().w(9).h(9).flex_none().rounded(error ? 1 : 99).bg(error ? "#2a2028" : RED).border(error ? 2 : 0).border_color("#e8473c"))
      .child(v_flex().flex_1().min_w(0)
        .child(div().truncate().font_family(SERIF).font_weight(700).text_size(13).text_color(TEXT).child(view.label(a)))
        .child(div().truncate().font_family(SERIF).italic().text_size(11).text_color(WAIT)
          .child(`${error ? "failed" : "waiting"} ${duration(now - (a.since ?? now))} · near ${trip ? stopAt(trip).near : "home"} · ${a.space_name ?? ""}`)))
      .child(button(`wait-go-${a.address}`, "Go", () => run("agent.focus", { terminal: a.address })));
  });
  return panel("Needs your word", `${waiting.length} waiting`, v_flex().gap(5).p(8).children(rows));
}

// The seal on a letter: wax, not the red of an agent waiting.
const seal = (unread) => div().w(16).h(16).flex_none().rounded(99).bg(unread ? SEAL : "#5a4a3a").border(1).border_color("#00000060")
  .flex().items_center().justify_center().child(div().text_size(8).text_color("#f0d8a8").child("✉"));

// The letters of the road, newest first. Reading or answering one never touches an agent.
export function letters(view, now) {
  const all = Object.values(view.book?.ledger?.letters ?? {}).sort((a, b) => b.at - a.at);
  if (!all.length) return null;
  const unread = all.filter((x) => !x.read).length;
  const body = v_flex().gap(6).p(8).children(all.map((x) => {
    const text = LETTERS[x.letter], open = view.reading === x.id;
    const fork = text.fork && ITINERARIES.jade.forks[text.fork];
    const row = h_flex().id(`letter-${x.id}`).items_center().gap(8).px(8).py(5).rounded(3).cursor_pointer().bg(open ? PARCH : "#2a2418")
      .border(1).border_color(open ? GOLD : BRONZE).hover((el) => el.bg(open ? PARCH : "#3a3220"))
      .on_click((_e, cx) => { view.reading = open ? null : x.id; if (!x.read) choose.letter(view, x.id, { read: true }); cx.notify(); })
      .child(seal(!x.read))
      .child(v_flex().flex_1().min_w(0)
        .child(div().truncate().font_family(SERIF).font_weight(x.read ? 400 : 700).text_size(12.5).text_color(open ? INK : TEXT).child(text.title))
        .child(small(`${name(x.place)} · ${x.read ? "read" : "unread"}`, open ? QUILL : DIM)));
    if (!open) return row;
    return v_flex().gap(0).child(row).child(v_flex().gap(6).px(10).py(8).rounded(3).bg(PARCH).border(1).border_color(BRONZE)
      .child(div().font_family(SERIF).italic().text_size(12.5).line_height(1.4).text_color(INK).child(text.text))
      .when(view.readMore === x.id, (el) => el.child(div().font_family(SERIF).text_size(12).line_height(1.4).text_color(INK).child(text.more)))
      .when(!!fork, (el) => el.child(v_flex().gap(4)
        .child(small(x.decided ? `At ${name(fork.at)} the caravan took the road ${fork.options[x.decided.choice].label.toLowerCase()}.`
          : `At ${name(fork.at)}, which road? Unless you say, it takes the first.`, QUILL))
        .children(Object.entries(fork.options).map(([key, o]) => {
          const on = (x.decided?.choice ?? x.choice ?? fork.default) === key;
          return div().id(`choose-${x.id}-${key}`).px(7).py(3).rounded(3).border(1).border_color(on ? INK : "#8a6a3288").bg(on ? "#d9c38e" : "#00000000")
            .font_family(SERIF).text_size(12).text_color(INK).when(!x.decided, (el) => el.cursor_pointer().hover((h) => h.bg("#e2cf9a"))
              .on_click((_e, cx) => { choose.letter(view, x.id, { choice: key }); cx.notify(); }))
            .child(`${on ? "◆ " : "◇ "}${o.label}`);
        }))))
      .child(h_flex().gap(6)
        .child(div().id(`more-${x.id}`).px(7).py(2).rounded(3).border(1).border_color(INK).cursor_pointer().font_family(SERIF).font_weight(700)
          .text_size(11.5).text_color(INK).on_click((_e, cx) => { view.readMore = view.readMore === x.id ? null : x.id; cx.notify(); })
          .child(view.readMore === x.id ? "Less" : "Read the story"))
        .child(div().id(`trace-${x.id}`).px(7).py(2).rounded(3).border(1).border_color(INK).cursor_pointer().font_family(SERIF).font_weight(700)
          .text_size(11.5).text_color(INK).on_click((_e, cx) => { view.trace(x.expedition, cx); })
          .child("Trace the route"))
        .child(div().id(`later-${x.id}`).px(7).py(2).cursor_pointer().font_family(SERIF).italic().text_size(11.5).text_color(QUILL)
          .on_click((_e, cx) => { view.reading = null; cx.notify(); }).child("Later"))));
  }));
  return panel("Letters", unread ? `${unread} unread` : "all read", body, view.fold("Letters"));
}

// A new expedition, before it sets out: where it is bound, how far and for how long, what it carries, and the other
// journeys it could take instead. Left alone, it rides the one chosen for it.
export function departure(view, e) {
  const pace = view.book.ledger.settings.pace, chapter = e.itinerary && ITINERARIES[e.itinerary.id];
  const r = routeOf(e.path), hours = (r.km / 11285.9) * PACES[pace];
  const goods = e.goods ?? DEPARTURE.default, way = chapter ? "jade" : e.journey?.mode === "wander" ? "wander" : "discover";
  const fresh = newOn(view.book.ledger.discoveries, e.path).places.length;
  const chip = (id, label, on, onClick) => div().id(id).px(6).py(1).rounded(3).cursor_pointer().border(1).border_color(on ? GOLD : BRONZE)
    .bg(on ? "#4a3d1c" : HEAD).font_family(SERIF).text_size(11.5).text_color(on ? GOLD : TEXT).on_click(onClick).child(label);
  const title = chapter ? `${chapter.title}: ${name(e.home)} to ${name(e.path.at(-1))}`
    : way === "wander" ? `Out from ${name(e.home)}, wherever the roads lead` : `Somewhere new: ${name(e.home)} to ${name(e.path.at(-1))}`;
  const blurb = chapter ? chapter.blurb : way === "wander" ? "Out to another home city and back, by a different road."
    : "By the roads with the most places your caravans have not found yet, then home another way.";
  return v_flex().gap(5).mt(2).p(7).rounded(3).bg("#2a2418").border(1).border_color(GOLD)
    .child(div().font_family(SERIF).font_weight(700).text_size(12.5).text_color(GOLD).child(title))
    .child(small(blurb))
    .child(small(`${kms(r.km)} · about ${hours < 1 ? `${Math.round(hours * 60)} minutes` : `${hours.toFixed(1)} hours`} of work at ${PACE_NAMES[pace]} pace${fresh ? ` · ${fresh} new place${fresh === 1 ? "" : "s"}` : ""}`))
    .child(small(DEPARTURE.question, TEXT))
    .child(h_flex().flex_wrap().gap(4).children(Object.entries(DEPARTURE.options).map(([key, label]) =>
      chip(`goods-${e.id}-${key}`, label, goods === key, (_e, cx) => { choose.departure(view, e.id, { cargo: key }); cx.notify(); }))))
    .child(small("Which journey? Chosen for you unless you pick another.", TEXT))
    .child(h_flex().flex_wrap().gap(4).children([["jade", "The Jade Road"], ["discover", "Somewhere new"], ["wander", "Wander"]].map(([key, label]) =>
      chip(`way-${e.id}-${key}`, label, way === key, (_e, cx) => { if (way !== key) choose.departure(view, e.id, { itinerary: key }); cx.notify(); }))))
    .child(div().id(`trace-${e.id}`).cursor_pointer().font_family(SERIF).italic().text_size(11).text_color(GOLD)
      .on_click((_e, cx) => view.trace(e.id, cx)).child("Trace the route"));
}

// What an expedition does after its present journey, and the choices: left alone, it goes somewhere new.
function nextJourney(view, e, pick) {
  const place = e.nextJourney?.mode === "place" ? e.nextJourney.to : null;
  const now = e.next === "jade" ? "jade" : place ? "place" : e.way === "wander" ? "wander" : "auto";
  const label = { jade: "the Jade Road", place: `to ${name(place)}`, wander: "out to another home city and back",
    auto: "somewhere new, chosen when it is home again" }[now];
  return v_flex().gap(2)
    .child(small(`Next${e.itinerary ? ", after this chapter" : ""}: ${label}`, QUILL))
    .child(h_flex().flex_wrap().gap(4)
      .child(pick(`next-auto-${e.id}`, "Somewhere new", now === "auto", (_e, cx) => { choose.next(view, e.id, "auto"); cx.notify(); }))
      .when(e.itinerary?.id !== "jade", (el) => el.child(pick(`next-jade-${e.id}`, "The Jade Road", now === "jade", (_e, cx) => { choose.next(view, e.id, "jade"); cx.notify(); })))
      .child(pick(`next-wander-${e.id}`, "Wander", now === "wander", (_e, cx) => { choose.next(view, e.id, "wander"); cx.notify(); })));
}

const SAID_AS = { history: "In their words", account: "As told of them", legend: "Legend" };

// The travellers of history an expedition has kept company with: where they met, how far they rode together, the
// small kindness, the keepsake, the tales heard and what they really said; and for those not met yet, where to look.
// What they say on the road is imagined; only the lines marked with a source are theirs.
function companions(l, line, view) {
  const mem = l.companions ?? {}, met = FAMOUS.filter((f) => mem[f.key]?.meetings.length || mem[f.key]?.kindness);
  const unmet = FAMOUS.filter((f) => !met.includes(f));
  const open = view.companion;
  return v_flex().gap(3)
    .child(small(met.length ? "Everything they say on the road is imagined, except the lines marked with a source." : "None met yet. When one rides your road, they keep you company for a while.", QUILL))
    .children(met.map((f) => {
      const m = mem[f.key], w = WORDS[f.key], first = m.meetings[0], last = m.meetings.at(-1), on = open === f.key;
      const row = h_flex().id(`companion-${f.key}`).gap(6).items_center().px(2).rounded(3).cursor_pointer().hover((el) => el.bg("#e2cf9a"))
        .on_click((_e, cx) => { view.companion = on ? null : f.key; cx.notify(); })
        .child(div().w(10).flex_none().text_size(10).text_color(QUILL).child(on ? "▾" : "▸"))
        .child(div().flex_1().min_w(0).truncate().font_family(SERIF).font_weight(700).text_size(12.5).text_color(INK).child(`★ ${f.name}`))
        .child(small(`${m.meetings.length || 1} meeting${m.meetings.length > 1 ? "s" : ""}${m.km >= 1 ? ` · ${kms(m.km)}` : ""}`, QUILL));
      if (!on) return row;
      return v_flex().gap(2).child(row).child(v_flex().gap(2).pl(16).pb(4)
        .when(!!first, (el) => el.child(small(`First met near ${name(first.place)}${last !== first ? `; last parted at ${name(last.to)}` : `; parted at ${name(first.to)}`}.`, INK)))
        .when(!!m.kindness, (el) => el.child(small(`Imagined: “${w.kindness.give}” (${name(m.kindness.place)})`, QUILL)))
        .when(!!m.gift, (el) => el.child(line(`Keepsake: ${m.gift.item}, given near ${name(m.gift.place)}`)))
        .children((m.heard ?? []).map((i) => small(`Tale: ${f.tales[i].split(". ")[0]}.`, INK)))
        .when(!!w.said, (el) => el.child(small(`${SAID_AS[w.said.kind]}: “${w.said.text}” (${w.said.source})`, INK))));
    }))
    .when(unmet.length > 0, (el) => el.child(small(`Not met yet: ${unmet.length}`, QUILL)).children(unmet.map((f) =>
      small(`◇ ${f.name}, ${f.role.toLowerCase()}. ${hintOf(f.key)}`, QUILL))));
}

// The passport by region: how much of each is found, and the places in one, opened. A place not found yet can be
// made the next journey of the expedition of the space in front.
function regions(view, l, target) {
  const found = (id) => !!l.discoveries[id], open = view.region;
  const rows = REGIONS.map((r) => {
    const n = r.places.filter(found).length, on = open === r.id;
    const row = h_flex().id(`region-${r.id}`).items_center().gap(6).px(2).rounded(3).cursor_pointer().hover((el) => el.bg("#e2cf9a"))
      .on_click((_e, cx) => { view.region = on ? null : r.id; cx.notify(); })
      .child(div().w(10).flex_none().text_size(10).text_color(QUILL).child(on ? "▾" : "▸"))
      .child(div().flex_1().min_w(0).truncate().font_family(SERIF).text_size(12).text_color(INK).child(r.name))
      .child(div().w(120).flex_none().h(6).rounded(2).bg("#c9b27a")
        .when(n > 0, (el) => el.child(div().h(6).rounded(2).w(Math.round((120 * n) / r.places.length)).bg(n === r.places.length ? "#5a7a3a" : QUILL))))
      .child(div().w(38).flex_none().font_family(SERIF).text_size(11).text_color(QUILL).child(`${n}/${r.places.length}`));
    if (!on) return row;
    return v_flex().gap(2).child(row).child(h_flex().flex_wrap().gap(4).pl(16).pb(4).children(r.places.map((id) => {
      if (found(id)) return div().font_family(SERIF).text_size(11.5).text_color(INK).child(`${name(id)}${l.discoveries[id].count > 1 ? ` ×${l.discoveries[id].count}` : ""}`);
      const next = target?.nextJourney?.mode === "place" && target.nextJourney.to === id;
      return div().id(`go-${id}`).px(5).rounded(3).border(1).border_color(next ? INK : "#8a6a3288").bg(next ? "#d9c38e" : "#00000000")
        .font_family(SERIF).italic().text_size(11.5).text_color(QUILL)
        .when(!!target, (el) => el.cursor_pointer().hover((h) => h.bg("#e2cf9a"))
          .on_click((_e, cx) => { choose.next(view, target.id, next ? "auto" : id); cx.notify(); }))
        .child(`${next ? "◆" : "◇"} ${name(id)}`);
    })));
  });
  return v_flex().gap(3)
    .child(small(target ? `Open a region; a place not found yet, clicked, is where ${l.spaces[target.space]?.name ?? "this space"}'s caravan goes next.`
      : "Open a region to see its places.", QUILL))
    .children(rows);
}

// The Book of Roads, as a sheet over the map: the passport of places found, chapters, goods, facts and settings.
export function bookSheet(view, now, mapH) {
  const l = view.book?.ledger;
  const sheet = v_flex().id("book").absolute().left(10).top(10).w(360).h(mapH - 20).rounded(4).border(2).border_color(BRONZE).bg(PARCH)
    .shadow_lg().overflow_hidden()
    .on_mouse_down("left", (_e, cx) => cx.stop_propagation())
    .on_scroll_wheel((_e, cx) => cx.stop_propagation());
  const head = h_flex().flex_none().items_center().gap(8).px(12).py(8).border_b(1).border_color("#8a6a3288")
    .child(v_flex().flex_1().min_w(0)
      .child(div().font_family(SERIF).italic().text_size(11).text_color(QUILL).child("The Book of Roads"))
      .child(div().font_family(SERIF).font_weight(700).text_size(17).text_color(INK).child("Passport")))
    .child(div().id("book-close").w(24).h(24).flex().items_center().justify_center().rounded(3).border(1).border_color(BRONZE).cursor_pointer()
      .font_family(SERIF).font_weight(700).text_size(15).text_color(INK).hover((el) => el.bg("#d9c38e"))
      .on_click((_e, cx) => view.toggleBook(cx)).child("×"));
  if (!l) {
    return sheet.child(head).child(div().p(12).font_family(SERIF).italic().text_size(12.5).text_color(QUILL)
      .child(view.book?.note ?? "The book is not open yet."));
  }
  const heading = (text) => div().mt(8).font_family(SERIF).font_weight(700).text_size(10.5).text_color(QUILL).child(text.toUpperCase());
  const line = (text, color = INK) => div().font_family(SERIF).text_size(12.5).line_height(1.35).text_color(color).child(text);
  const found = Object.entries(l.discoveries).sort((a, b) => (b[1].first ?? 0) - (a[1].first ?? 0));
  const stamps = l.journal.filter((j) => j.kind === "stamp");
  const pick = (id, label, on, onClick) => div().id(id).px(7).py(2).rounded(3).cursor_pointer().border(1).border_color(on ? INK : "#8a6a3288")
    .bg(on ? "#d9c38e" : "#00000000").font_family(SERIF).text_size(11.5).text_color(INK).on_click(onClick).child(label);
  const day = (at) => (at ? new Date(at).toLocaleDateString(undefined, { day: "numeric", month: "short" }) : "before the passport");
  const expeditions = Object.values(l.spaces).map((s) => [s, l.expeditions[s.expedition]]).filter(([, e]) => e);
  const front = spaces().find((sp) => sp.active)?.id;
  const target = expeditions.find(([s]) => s.id === front)?.[1] ?? expeditions[0]?.[1] ?? null;
  const body = v_flex().gap(4).px(12).py(10)
    .child(h_flex().gap(10)
      .child(v_flex().child(div().font_family(SERIF).font_weight(700).text_size(20).text_color(INK).child(String(found.length)))
        .child(small(`of ${FINDABLE} places found`, QUILL)))
      .child(v_flex().child(div().font_family(SERIF).font_weight(700).text_size(20).text_color(INK).child(String(stamps.length)))
        .child(small("stamps", QUILL)))
      .child(v_flex().child(div().font_family(SERIF).font_weight(700).text_size(20).text_color(INK)
        .child(String(expeditions.reduce((n, [, e]) => n + (e.chapters?.length ?? 0), 0))))
        .child(small("chapters finished", QUILL))))
    .when(!!view.book.note, (el) => el.child(div().mt(6).p(6).rounded(3).bg("#e9c9a0").font_family(SERIF).text_size(11.5).text_color(INK).child(view.book.note)))
    .child(heading("Expeditions"))
    .children(expeditions.length ? expeditions.map(([s, e]) => v_flex().gap(1)
      .child(line(`${s.name} · ${kms(e.km)} ridden · ${duration(e.worked)} of work`))
      .child(small(whereabouts(view.book, e), QUILL))
      .when(departed(e), (el) => el.child(nextJourney(view, e, pick)))
      .children(s.archived.map((id) => l.expeditions[id]).filter(Boolean).map((old) => h_flex().gap(6).items_center()
        .child(small(`Also kept: ${kms(old.km)} ridden from ${name(old.home)}`, QUILL))
        .child(div().id(`continue-${old.id}`).cursor_pointer().font_family(SERIF).italic().text_size(11).text_color("#7a4a08")
          .on_click((_e, cx) => { choose.continueWith(view, s.id, old.id); cx.notify(); }).child("Continue this one")))))
      : [small("No expedition yet: one sets out when an agent of a space reports its status.", QUILL)])
    .child(heading("Stamps"))
    .children(stamps.length ? stamps.map((j) => line(`◈ ${name(j.place)} · ${day(j.at)}`)) : [small("None yet. The first is at Khotan.", QUILL)])
    .child(heading("Companions of the road"))
    .child(companions(l, line, view))
    .child(heading("Goods"))
    .children(Object.values(l.cargo).length ? Object.values(l.cargo).map((c) => v_flex()
      .child(line(`${CARGO[c.item]?.name ?? c.item}, from ${name(c.origin)}`))
      .child(small(CARGO[c.item]?.text ?? "", QUILL))) : [small("Nothing loaded yet.", QUILL)])
    .child(heading("Learned on the road"))
    .children(Object.keys(l.learned ?? {}).length ? Object.keys(l.learned).map((id) => v_flex()
      .child(line(FACTS[id].text))
      .child(small(`${FACTS[id].kind === "history" ? "History" : FACTS[id].kind} · ${FACTS[id].sources.map((k) => `${SOURCES[k].where}: ${SOURCES[k].title}`).join("; ")}`, QUILL)))
      : [small("Facts are learned at the places of a chapter.", QUILL)])
    .child(heading(`Places found · ${found.length} of ${FINDABLE}`))
    .child(regions(view, l, target))
    .child(heading("Pace"))
    // The layout's option sets the pace; without the layout, the book does.
    .when(!!option("pace"), (el) => el.child(line(`${PACE_NAMES[l.settings.pace]}: ${PACES[l.settings.pace]} working hours from Chang'an to Constantinople`))
      .child(small("Change it in Settings > Look > Pace. A change keeps every caravan where it is.", QUILL)))
    .when(!option("pace"), (el) => el
      .child(small("Working hours to ride from Chang'an to Constantinople. A change keeps every caravan where it is.", QUILL))
      .child(h_flex().flex_wrap().gap(4).children(Object.keys(PACES).map((p) =>
        pick(`pace-${p}`, `${PACE_NAMES[p]} · ${PACES[p]}h`, l.settings.pace === p, (_e, cx) => { choose.pace(view, p); cx.notify(); })))))
    .child(heading("Journeys"))
    .child(small("Expeditions: each space rides as one company. Classic: every agent rides its own road.", QUILL))
    .child(h_flex().gap(4)
      .child(pick("style-expedition", "Expeditions", l.settings.style === "expedition", (_e, cx) => { choose.style(view, "expedition"); cx.notify(); }))
      .child(pick("style-classic", "Classic", l.settings.style === "classic", (_e, cx) => { choose.style(view, "classic"); cx.notify(); })));
  return sheet.child(head).child(div().id("book-body").flex_1().min_h(0).overflow_y_scrollbar().child(body));
}

export const foundCount = (book) => Object.keys(book?.ledger?.discoveries ?? {}).length;
export const unreadCount = (book) => Object.values(book?.ledger?.letters ?? {}).filter((x) => !x.read).length;
export { FINDABLE };
