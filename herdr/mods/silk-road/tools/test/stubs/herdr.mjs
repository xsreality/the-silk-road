// A stand-in for Herdr: the agents, terminals and spaces a scene sets, and a record of everything the mod asks of it.
export const host = {
  agents: [], terminals: [], spaces: [], props: {}, options: {}, visible: true, active: true, checking: false,
  settings: { zoom: 1, sounds: { enabled: true } }, shared: {},
  notes: [], sounds: [], runs: [], order: null, rows: {}, focused: null, machines: [], hcMachines: [], asked: 0,
};

export const agents = () => host.agents;
export const terminals = () => host.terminals;
export const spaces = () => host.spaces;
export const focused = () => host.focused;
export const machines = () => [{ name: null, layout: "ready" }, ...host.machines];
// `hc machine ls --json`, the only thing the mod asks of it.
export const hc = async () => { host.asked++; return { code: 0, stdout: JSON.stringify({ machines: host.hcMachines }), stderr: "" }; };
export const props = () => host.props;
export const settings = () => host.settings;
export const checking = () => host.checking;
export const layoutOptions = () => host.options;
export const window = () => ({ platform: "macos", titlebar: "none", buttons: false, maximized: false, fullscreen: false,
  active: host.active, visible: host.visible });
export const theme = () => ({ chrome: "#1c2132", border: "#3b2a14", dim: "#9d97ab", blocked: "#e8603f" });
export const run = (name, args) => { host.runs.push([name, args]); return null; };
export const notify = (n) => { host.notes.push(n); return `note-${host.notes.length}`; };
export const playSound = (s) => { host.sounds.push(s); return null; };
export const closeOverlay = (id) => { host.runs.push(["overlay.close", { id }]); return null; };
export const setAgentOrder = (list) => { host.order = list; return null; };
export const shared = (k) => host.shared[k] ?? null;
export const setShared = (k, v) => { host.shared[k] = v; return null; };
export const terminalRows = (address, from, count) => {
  const rows = host.rows[address];
  if (!rows) return null;
  return { total: rows.length, rows: rows.slice(from, from + count).map((r) => ({ cells: [...r].map((text) => ({ text, wide: false })), wrapped: false })) };
};
