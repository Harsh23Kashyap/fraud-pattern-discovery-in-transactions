import { type Arm, type StudyData, shown } from "./data";
import { ARM_NAME, T } from "./copy";
import { el } from "./svg";

// Recall at 100 by arm. Each label is the claim's own display value, so the chart shows only checked numbers.
export function renderRecall(box: HTMLElement, data: StudyData): void {
  const rows: [Arm, string][] = [
    ["B3", shown(data, "C10", 0)], ["A3", shown(data, "C24", 4)], ["A1", shown(data, "C5", 0)],
    ["A2", shown(data, "C5", 0)], ["B2", shown(data, "C5", 3)], ["B1", shown(data, "C16", 0)],
  ];
  const list = el("ul", { class: "recall-rows" });
  for (const [arm, label] of rows) {
    const li = el("li", arm === "A1" ? { class: "lead-arm" } : {});
    const name = el("span", { class: "arm" });
    name.append(el("span", { class: "code" }, arm), document.createTextNode(` ${ARM_NAME[arm]}`));
    const track = el("span", { class: "recall-track", "aria-hidden": "true" });
    const dot = el("span", { class: "recall-dot" });
    dot.style.setProperty("--at", `${data.recall_points[arm]}%`);
    track.appendChild(dot);
    li.append(name, track, el("span", { class: "value" }, label));
    list.appendChild(li);
  }
  const scale = el("div", { class: "recall-scale", "aria-hidden": "true" });
  scale.append(el("span", {}, T.recallLeft), el("span", {}, T.recallRight));
  box.replaceChildren(list, scale);
}
