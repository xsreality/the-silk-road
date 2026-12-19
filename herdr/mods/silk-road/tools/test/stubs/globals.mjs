// What the host provides as globals: localStorage (one per copy of the mod), a fixed clock, a seeded Math.random.
export class Storage {
  constructor(entries = {}) { this.map = new Map(Object.entries(entries)); this.writes = 0; this.bytes = 0; this.keys = {}; }
  get length() { return this.map.size; }
  key(i) { return [...this.map.keys()][i] ?? null; }
  getItem(k) { return this.map.has(k) ? this.map.get(k) : null; }
  setItem(k, v) {
    const s = String(v);
    this.map.set(k, s);
    this.writes++;
    this.bytes += s.length;
    this.keys[k] = (this.keys[k] ?? 0) + 1;
    if (this.fail?.(k, s)) { throw new Error(`storage failed writing ${k}`); }
  }
  removeItem(k) { this.map.delete(k); }
  clear() { this.map.clear(); }
  flush() { return Promise.resolve(); }
  dump() { return Object.fromEntries(this.map); }
}

export const clock = { t: Date.UTC(2026, 11, 19, 15, 0, 0) };
Date.now = () => clock.t;

let seed = 12345;
Math.random = () => ((seed = (Math.imul(seed, 1103515245) + 12345) >>> 0) / 4294967296);

globalThis.localStorage = new Storage();
globalThis.__clock = clock;
globalThis.__Storage = Storage;
