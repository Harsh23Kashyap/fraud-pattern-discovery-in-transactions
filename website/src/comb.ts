import type { Case } from "./data";
import { T } from "./copy";
import { clock, int, monthName } from "./format";
import { el, svg } from "./svg";

export interface CombView {
  root: HTMLElement;
  steps: number;
  show(step: number, current?: boolean): void;
}

const W = 1000;
const H = 100;
const PAD = 12;

// Draws the minute comb and the gap tally for one planted burst; show(step) reveals charges 0..step.
export function buildComb(c: Case): CombView {
  const { offsets, gaps, distinct_running: running } = c.burst;
  const span = offsets[offsets.length - 1];
  const domain = Math.max(span, 10);
  const root = el("div", { class: "chart-well" });

  const comb = svg("svg", { class: "comb-svg", viewBox: `0 0 ${W} ${H}`, preserveAspectRatio: "none", role: "img", "aria-label": T.combLabel(int(offsets.length)) });
  svg("line", { class: "baseline", x1: PAD, x2: W - PAD, y1: H - 4, y2: H - 4 }, comb);
  const stackAt = new Map<number, number>();
  const stackIndex = offsets.map((o) => {
    const k = stackAt.get(o) ?? 0;
    stackAt.set(o, k + 1);
    return k;
  });
  const tallest = Math.max(...stackAt.values());
  const unit = Math.min(60, (H - 12) / tallest);
  const xOf = (o: number): number => PAD + (o / domain) * (W - 2 * PAD);
  if (stackAt.size <= 5) comb.setAttribute("class", "comb-svg sparse");
  const ticks = offsets.map((o, i) => {
    const y0 = H - 6 - stackIndex[i] * unit;
    return svg("line", { class: "tick", x1: xOf(o), x2: xOf(o), y1: y0, y2: y0 - unit * 0.86 }, comb);
  });
  root.appendChild(comb);

  const start = c.burst.start_minute_of_day;
  const axis = el("div", { class: "axis-row" });
  axis.append(el("span", { class: "mono" }, clock(start)), el("span", { class: "mono" }, clock(start + domain)));
  root.appendChild(axis);
  const when = [String(c.day), monthName(c.host.month), String(c.host.year)] as const;
  const spanText = span === 0 ? T.spanZero(int(offsets.length), clock(start), ...when) : span < domain ? T.spanShort(int(span), ...when) : T.span(int(span), ...when);
  root.appendChild(el("p", { class: "axis-title" }, spanText));

  const finalCount = new Map<number, number>();
  for (const g of gaps) finalCount.set(g, (finalCount.get(g) ?? 0) + 1);
  const lengths = [...finalCount.keys()].sort((a, b) => a - b);
  const maxCount = Math.max(...finalCount.values());
  root.appendChild(el("p", { class: "tally-title", id: `tally-${c.id}` }, T.tallyTitle));
  const tally = el("ol", { class: "tally-list", "aria-labelledby": `tally-${c.id}` });
  const rows = lengths.map((g) => {
    const li = el("li");
    const bar = el("span", { class: "tally-bar" });
    const track = el("span", { class: "tally-track", "aria-hidden": "true" });
    track.appendChild(bar);
    const count = el("span", { class: "tally-count" });
    li.append(el("span", { class: "tally-len" }, T.gapLength(int(g))), track, count);
    tally.appendChild(li);
    return { g, li, bar, count };
  });
  root.appendChild(tally);

  const counters = el("dl", { class: "counters" });
  const chargesOut = el("dd");
  const lengthsOut = el("dd");
  const c1 = el("div"); c1.append(el("dt", {}, T.counterCharges), chargesOut);
  const c2 = el("div"); c2.append(el("dt", {}, T.counterLengths), lengthsOut);
  counters.append(c1, c2);
  root.appendChild(counters);

  const common = lengths.reduce((best, g) => (finalCount.get(g)! > finalCount.get(best)! ? g : best), lengths[0]);
  const summary = el("p", { class: "tally-summary" }, T.tallySummary(int(gaps.length), int(lengths.length), int(common), int(finalCount.get(common)!)));

  const show = (step: number, current = true): void => {
    ticks.forEach((t, i) => t.setAttribute("class", i < step || (i === step && !current) ? "tick" : i === step ? "tick current" : "tick future"));
    const now = new Map<number, number>();
    for (const g of gaps.slice(0, step)) now.set(g, (now.get(g) ?? 0) + 1);
    for (const row of rows) {
      const k = now.get(row.g) ?? 0;
      row.bar.style.width = `${((k / maxCount) * 100).toFixed(1)}%`;
      row.count.textContent = T.gapCount(int(k));
      row.li.className = k > 1 ? "repeat" : k === 0 ? "future" : "";
    }
    chargesOut.textContent = int(step + 1);
    lengthsOut.textContent = int(step === 0 ? 0 : running[step - 1]);
  };

  const wrapper = el("div");
  wrapper.append(root, summary);
  return { root: wrapper, steps: offsets.length, show };
}
