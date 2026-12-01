import type { Arm, Case, StudyData } from "./data";
import { T } from "./copy";
import { int } from "./format";
import { el } from "./svg";
import { inList, rankText, statementTable, verdictText } from "./desk";

const ROWS = 9;
const ARMS: Arm[] = ["A1", "B2", "B3"];

// The first screen's saved example: the opening statement rows of one planted burst and the three decisions on it.
export function renderExample(box: HTMLElement, sub: HTMLElement, data: StudyData, c: Case, open: (id: string) => void): void {
  const tpl = data.templates[c.template];
  const units = data.contexts[String(c.replicate)].units;
  sub.textContent = T.exampleSub(tpl.paper_card, String(c.replicate), String(c.plant));
  box.replaceChildren();
  const table = statementTable(c, ROWS);
  const foot = el("tfoot");
  const tr = el("tr");
  tr.appendChild(el("td", { colspan: "3" }, T.exampleRowsMore(int(c.burst.ts_min.length - ROWS))));
  foot.appendChild(tr);
  table.appendChild(foot);
  const region = el("div", { class: "scroll-region plain-region", role: "region", "aria-label": T.exampleRowsLabel, tabindex: "0" });
  region.appendChild(table);
  box.appendChild(region);
  const list = el("ul", { class: "decisions-mini" });
  for (const arm of ARMS) {
    const li = el("li");
    li.append(el("span", { class: "code" }, arm), el("span", { class: "rank" }, rankText(c, arm, units)),
      el("span", { class: `verdict ${inList(c.arms[arm].p)}` }, verdictText(c.arms[arm].p)));
    list.appendChild(li);
  }
  box.appendChild(list);
  const link = el("a", { href: `#case=${c.id}`, class: "example-open" }, T.exampleOpen);
  link.addEventListener("click", (e) => { e.preventDefault(); open(c.id); });
  box.appendChild(link);
}
