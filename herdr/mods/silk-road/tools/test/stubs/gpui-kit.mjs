// A stand-in for gpui-kit that records the tree a render describes: every element built, its style calls, its
// children, its native loops and its handlers. Nothing is drawn; tools/test/scene.mjs measures and compares trees.
export const stats = { constructed: 0, loops: 0, transitions: 0, springs: 0 };

const KEEP = new Set(["left", "top", "w", "h", "opacity", "bg", "text_color", "text_size", "rounded", "border", "border_color",
  "font_weight", "italic", "absolute", "relative", "right", "max_w", "size_full", "truncate", "font_family", "items_center",
  "justify_center", "mt", "ml", "bottom", "px", "py", "p", "gap", "flex_1", "flex_none", "cursor_pointer", "tooltip", "whitespace_nowrap", "min_w", "overflow_hidden"]);

export class El {
  constructor(kind, src) {
    stats.constructed++;
    this.kind = kind;
    this.src = src ?? null;
    this.style = {};
    this.kids = [];
    this.loops = [];
    this.handlers = {};
    this.elId = null;
    return new Proxy(this, {
      get(target, prop, receiver) {
        if (prop in target || typeof prop === "symbol") return Reflect.get(target, prop, receiver);
        if (prop.startsWith("on_") || prop === "hover" || prop === "track_focus") {
          return (...args) => { target.handlers[prop] = args[args.length - 1]; return receiver; };
        }
        return (...args) => { if (KEEP.has(prop)) target.style[prop] = args.length ? args[0] : true; return receiver; };
      },
    });
  }
  id(v) { this.elId = String(v); return this; }
  child(x) { if (x != null && x !== false) this.kids.push(x); return this; }
  children(list) { for (const x of list ?? []) this.child(x); return this; }
  when(cond, fn) { return cond ? fn(this) : this; }
  loop(prop, policy) { stats.loops++; this.loops.push(["loop", prop, policy]); return this; }
  transition(prop, policy) { stats.transitions++; this.loops.push(["transition", prop, policy]); return this; }
  spring(prop, policy) { stats.springs++; this.loops.push(["spring", prop, policy]); return this; }
  frames(list, ms) { this.loops.push(["frames", list.length, ms]); return this; }
}

export class View {}
export const div = () => new El("div");
export const image = (src) => new El("image", src);
export const svg = (src) => new El("svg", src);

const chain = () => {
  const p = new Proxy({}, { get: (_t, prop) => (prop === "build" ? () => ({ path: true }) : () => p) });
  return p;
};
export const PathBuilder = { fill: () => chain(), stroke: () => chain() };
export const Background = { linear_gradient: (...args) => ({ gradient: args }), stop: (c, at) => ({ c, at }) };

globalThis.window = { paint_path: (path, bg) => new El("path", typeof bg === "string" ? bg : "gradient"), localStorage: globalThis.localStorage };
