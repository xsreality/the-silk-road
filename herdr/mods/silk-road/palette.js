// The look shared by every part of the map: Palatino, bronze edges, navy panels, gold headings, parchment.
import { div } from "gpui-kit";
import { v_flex, h_flex } from "gpui-base";

export const SERIF = "Palatino";
export const BACK = "#120f0d", PANEL = "#1c2132", HEAD = "#252b40", GOLD = "#e2bf6a", BRONZE = "#8a6a32", EDGE = "#3b2a14";
export const TEXT = "#ece0c4", DIM = "#9d97ab", PARCH = "#ead7a8", INK = "#2b1a10", FEAST = "#e89ab0";
// Letters are parchment and sealing wax: never the red of an agent that needs you.
export const SEAL = "#7a3b1e", QUILL = "#6b5330";

export const dot = (color, size = 8) => div().w(size).h(size).flex_none().rounded(99).bg(color).border(1).border_color("#00000066");

// A framed panel: bronze edge, navy body, a gold small-caps heading. Given `fold`, clicking the heading folds it away.
export function panel(title, note, body, fold) {
  const open = !fold || fold.open;
  return v_flex().relative().flex_none().rounded(4).border(2).border_color(BRONZE).bg(PANEL).overflow_hidden()
    .child(h_flex().flex_none().items_center().gap(8).px(12).py(7).bg(HEAD).when(open, (el) => el.border_b(1).border_color(BRONZE))
      .when(!!fold, (el) => el.id(`fold-${title}`).cursor_pointer().hover((h) => h.bg("#2c3350"))
        .tooltip(open ? "Click to fold this panel away" : "Click to open this panel")
        .on_click((_e, cx) => fold.toggle(cx)))
      .child(div().w(10).text_color(GOLD).text_size(fold ? 11 : 9).child(fold ? (open ? "▾" : "▸") : "◆"))
      .child(div().flex_none().font_family(SERIF).font_weight(700).text_size(15).text_color(GOLD).child(title.toUpperCase()))
      .child(div().flex_1())
      .child(div().min_w(0).truncate().font_family(SERIF).italic().text_size(11.5).text_color(DIM).child(note ?? "")))
    .when(open, (el) => el.child(body));
}

export function button(id, label, onClick, on = false) {
  return div().id(id).px(9).py(3).rounded(3).border(1).border_color(on ? GOLD : BRONZE).bg(on ? "#4a3d1c" : HEAD).cursor_pointer()
    .font_family(SERIF).font_weight(700).text_size(12.5).text_color(GOLD)
    .hover((el) => el.bg("#323a56")).on_click(onClick).child(label);
}

// A button on parchment: ink on paper, or paper on ink when it is the main action or switched on.
export function inkButton(id, label, onClick, on = false) {
  return div().id(id).px(9).py(2).rounded(3).border(1).border_color(INK).bg(on ? INK : "#00000000").cursor_pointer()
    .font_family(SERIF).font_weight(700).text_size(12).text_color(on ? PARCH : INK)
    .hover((el) => el.bg(on ? "#3d2818" : "#d9c38e")).on_click(onClick).child(label);
}
