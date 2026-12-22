// Word from helpers on other machines: those that finished or need you, until you look at them.
import { terminals } from "herdr";
import { machineOf } from "./machines.js";

// How long the fire takes from a machine to the party, in ms.
export const RUN = 1700;

// Herdr counts a terminal's turns and labels it with the last one looked at, on any screen.
export const unread = (k) => (k.status === "done" || k.status === "blocked") && k.turn > Number(k.labels?.["herdr.seen"] ?? 0);

const keyOf = (k) => `${k.address}:${k.turn}`;

// When each piece of news was first heard by a copy of the mod. What it finds as it starts is old news.
export class Ear {
  heard = null;

  listen(now) {
    const was = this.heard;
    this.heard = new Map(terminals().filter((k) => k.state === "live" && machineOf(k.address) && unread(k))
      .map((k) => [keyOf(k), was ? was.get(keyOf(k)) ?? now : -Infinity]));
  }

  at(k) { return this.heard?.get(keyOf(k)) ?? null; }

  running(now) { return [...this.heard?.values() ?? []].some((at) => now - at < RUN + 150); }
}

// The news of these machines, first what needs you, then in the order it came.
export function newsOf(machines, ear) {
  return machines.flatMap((m) => m.helpers.filter((x) => unread(x.k)).map((x) => ({ ...x, m, blocked: x.k.status === "blocked", at: ear.at(x.k) })))
    .sort((x, y) => y.blocked - x.blocked || (x.k.status_ms ?? 0) - (y.k.status_ms ?? 0));
}
