import type { Case, Context } from "./data";
import { T } from "./copy";
import { int } from "./format";
import { svg } from "./svg";

const W = 420;
const H = 340;
const L = 58;
const R = 404;
const TOP = 30;
const B = 288;
const X_MAX = 500;
const Y_MIN = 10;
const Y_MAX = 500;

const lx = (v: number): number => L + (Math.log10(Math.max(1, v)) / Math.log10(X_MAX)) * (R - L);
const ly = (v: number): number => B - ((Math.log10(v) - Math.log10(Y_MIN)) / (Math.log10(Y_MAX) - Math.log10(Y_MIN))) * (B - TOP);

// The MG-t plane in the paper's orientation: x = distinct gaps, y = transactions. The fitted line is the record's
// e = C (n - 1)^theta, so a card-month left of it has fewer distinct gaps than the line predicts.
export function buildPlane(c: Case, ctx: Context): SVGElement {
  const root = svg("svg", { class: "plane-svg", viewBox: `0 0 ${W} ${H}`, role: "img", "aria-labelledby": "plane-title" });
  const title = svg("title", { id: "plane-title" }, root);
  title.textContent = T.planeTitle;
  const e = (n: number): number => ctx.mgt_line.C * Math.pow(n - 1, ctx.mgt_line.theta);

  const ns: number[] = [];
  for (let i = 0; i <= 60; i++) ns.push(Y_MIN * Math.pow(Y_MAX / Y_MIN, i / 60));
  const linePts = ns.map((n) => [lx(Math.min(X_MAX, e(n))), ly(n)] as const);
  const side = [`${L},${ly(Y_MIN)}`, ...linePts.map(([x, y]) => `${x.toFixed(1)},${y.toFixed(1)}`), `${L},${ly(Y_MAX)}`].join(" ");
  svg("polygon", { class: "marked-side", points: side }, root);

  for (const t of [1, 10, 100]) svg("line", { class: "grid", x1: lx(t), x2: lx(t), y1: TOP, y2: B }, root);
  for (const t of [10, 100]) svg("line", { class: "grid", x1: L, x2: R, y1: ly(t), y2: ly(t) }, root);
  svg("line", { class: "axis", x1: L, x2: R, y1: B, y2: B }, root);
  svg("line", { class: "axis", x1: L, x2: L, y1: TOP, y2: B }, root);
  for (const t of [1, 10, 100]) {
    const tx = svg("text", { x: lx(t), y: B + 18, "text-anchor": "middle" }, root);
    tx.textContent = int(t);
  }
  for (const t of [10, 100]) {
    const ty = svg("text", { x: L - 8, y: ly(t) + 4, "text-anchor": "end" }, root);
    ty.textContent = int(t);
  }
  const xt = svg("text", { x: (L + R) / 2, y: B + 40, "text-anchor": "middle" }, root);
  xt.textContent = T.planeAxisX;
  const yt = svg("text", { x: 6, y: TOP - 12 }, root);
  yt.textContent = T.planeAxisY;

  const ceiling = ns.filter((n) => n - 1 <= X_MAX).map((n) => `${lx(n - 1).toFixed(1)},${ly(n).toFixed(1)}`).join(" ");
  svg("polyline", { class: "ceiling", points: ceiling }, root);
  svg("polyline", { class: "line", points: linePts.map(([x, y]) => `${x.toFixed(1)},${y.toFixed(1)}`).join(" ") }, root);
  if (ctx.n_p99 >= Y_MIN && ctx.n_p99 <= Y_MAX) {
    svg("line", { class: "p99", x1: L, x2: R, y1: ly(ctx.n_p99), y2: ly(ctx.n_p99) }, root);
    const lab = svg("text", { x: L + 8, y: ly(ctx.n_p99) - 6 }, root);
    lab.textContent = T.planeP99;
  }
  const marked = svg("text", { x: L + 8, y: TOP + 16, class: "label-strong" }, root);
  marked.textContent = T.planeMarked;

  ctx.plants.forEach(([n, dg], i) => {
    if (i === c.plant || n < Y_MIN) return;
    svg("circle", { class: "other", cx: lx(dg), cy: ly(Math.min(Y_MAX, n)), r: 3.5 }, root);
  });
  const cx = lx(c.dg);
  const cy = ly(Math.min(Y_MAX, c.n));
  const expected = e(c.n);
  if (c.dg < expected) svg("line", { class: "gap-to-line", x1: cx, x2: lx(Math.min(X_MAX, expected)), y1: cy, y2: cy }, root);
  svg("circle", { class: "case", cx, cy, r: 6 }, root);
  return root;
}
