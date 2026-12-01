import { type Arm, type Case, type Outcome, type StudyData, OUTCOMES, shown } from "./data";
import { ARM_NAME, OUTCOME_LABEL, T } from "./copy";
import { buildComb } from "./comb";
import { buildPlane } from "./plane";
import { Playback, reducedMotion, type PlayState } from "./playback";
import { readPrefs, writePrefs } from "./prefs";
import { downloadJson } from "./export";
import { icon } from "./icons";
import { cents, clock, int, money, monthName } from "./format";
import { el } from "./svg";

const PREFS_KEY = "fgd-desk-v1";
const NOTE_MAX = 280;
const MAIN_ARMS: Arm[] = ["A1", "B2", "B3"];
const OTHER_ARMS: Arm[] = ["A3", "B1", "A2"];

interface Prefs { case: string; notes: Record<string, string> }

function loadPrefs(): Prefs {
  const raw = readPrefs<Prefs>(PREFS_KEY, { case: "", notes: {} });
  const notes: Record<string, string> = {};
  if (raw.notes && typeof raw.notes === "object") {
    for (const [k, v] of Object.entries(raw.notes)) if (typeof v === "string") notes[k] = v.slice(0, NOTE_MAX);
  }
  return { case: typeof raw.case === "string" ? raw.case : "", notes };
}

export function outcomeCount(data: StudyData, o: Outcome): string {
  const total = shown(data, "C8", 1);
  if (o === "both") return T.outcomeCount(shown(data, "C8", 0), total);
  if (o === "neither") return T.outcomeCount(shown(data, "C8", 2), total);
  return T.outcomeCount(shown(data, "C7", o === "A1 only" ? 3 : 4), total);
}

export function inList(p: number): "in" | "out" | "edge" {
  return p >= 1 ? "in" : p <= 0 ? "out" : "edge";
}

export function verdictText(p: number): string {
  const v = inList(p);
  return v === "in" ? T.inList : v === "out" ? T.outList : T.edgeList(p.toFixed(2));
}

export function rankText(c: Case, arm: Arm, units: number): string {
  const a = c.arms[arm];
  return a.tied > 1 ? T.tiedRank(int(a.above + 1), int(units), int(a.tied - 1)) : T.rank(int(a.above + 1), int(units));
}

export interface Desk { select(id: string, focus?: boolean): void }

export function mountDesk(app: HTMLElement, data: StudyData, wanted?: string): Desk {
  const prefs = loadPrefs();
  const byId = new Map(data.cases.map((c) => [c.id, c]));
  const startId = (wanted && byId.has(wanted) && wanted) || (byId.has(prefs.case) && prefs.case) || data.cases.find((c) => c.outcome === "A1 only")!.id;
  let current = byId.get(startId)!;
  let playback: Playback | undefined;

  app.replaceChildren();
  const picker = el("aside", { class: "picker", "aria-label": T.pickerLabel });
  const outcomes = el("fieldset");
  outcomes.appendChild(el("legend", {}, T.outcomeLegend));
  for (const o of OUTCOMES) {
    const label = el("label", { class: "choice" });
    const input = el("input", { type: "radio", name: "outcome", value: o, id: `outcome-${o.replace(/\s+/g, "-")}` });
    const text = el("span");
    text.append(el("span", { class: "choice-main" }, OUTCOME_LABEL[o]), el("span", { class: "choice-meta" }, outcomeCount(data, o)));
    label.append(input, text);
    outcomes.appendChild(label);
  }
  const cases = el("fieldset");
  const pickerInner = el("div", { class: "picker-inner" });
  pickerInner.append(outcomes, cases);
  picker.appendChild(pickerInner);
  const inspector = el("div", { class: "inspector", id: "inspector" });
  app.append(picker, inspector);

  function renderCases(o: Outcome): void {
    cases.replaceChildren(el("legend", {}, T.caseLegend));
    const group = data.cases.filter((c) => c.outcome === o);
    if (group.length === 0) { cases.appendChild(el("p", { class: "small" }, T.emptyGroup)); return; }
    for (const t of Object.keys(data.templates)) {
      const inT = group.filter((c) => c.template === t);
      if (inT.length === 0) continue;
      const box = el("div", { class: "card-group" });
      box.appendChild(el("p", { class: "card-group-title" }, T.cardGroup(data.templates[t].paper_card, data.templates[t].paper_label)));
      for (const c of inT) {
        const label = el("label", { class: "choice" });
        const input = el("input", { type: "radio", name: "case", value: c.id, id: `case-${c.id}` });
        if (c.id === current.id) input.checked = true;
        const text = el("span");
        text.append(el("span", { class: "choice-main" }, T.caseChoice(String(c.replicate), String(c.plant))),
          el("span", { class: "choice-meta" }, T.caseChoiceMeta(int(c.n), int(c.dg))));
        label.append(input, text);
        box.appendChild(label);
      }
      cases.appendChild(box);
    }
  }

  function checkOutcome(o: Outcome): void {
    const input = outcomes.querySelector<HTMLInputElement>(`input[value="${o}"]`);
    if (input) input.checked = true;
  }

  function save(): void {
    writePrefs(PREFS_KEY, { case: current.id, notes: prefs.notes });
  }

  function select(id: string, focus = false): void {
    const c = byId.get(id);
    if (!c) return;
    const sameGroup = c.outcome === current.outcome && cases.querySelector(`input[value="${c.id}"]`) !== null;
    current = c;
    checkOutcome(c.outcome);
    if (sameGroup) {
      const input = cases.querySelector<HTMLInputElement>(`input[value="${c.id}"]`);
      if (input) input.checked = true;
    } else {
      renderCases(c.outcome);
    }
    renderInspector();
    save();
    try { history.replaceState(null, "", `#case=${c.id}`); } catch { /* sandboxed frames refuse history changes; the desk still works */ }
    if (focus) {
      const h = inspector.querySelector<HTMLElement>("h3");
      h?.focus();
    }
  }

  outcomes.addEventListener("change", (e) => {
    const o = (e.target as HTMLInputElement).value as Outcome;
    const first = data.cases.find((c) => c.outcome === o);
    if (first) select(first.id);
  });
  cases.addEventListener("change", (e) => select((e.target as HTMLInputElement).value));

  function renderInspector(): void {
    playback?.dispose();
    const c = current;
    const ctx = data.contexts[String(c.replicate)];
    const tpl = data.templates[c.template];
    inspector.replaceChildren();

    const head = el("header", { class: "case-head" });
    head.append(el("h3", { tabindex: "-1", id: "case-title" }, T.caseTitle(tpl.paper_card, String(c.replicate), String(c.plant))),
      el("p", { class: "case-sub" }, T.caseSub(tpl.paper_label, String(c.host.user), String(c.host.card), monthName(c.host.month), String(c.host.year))));
    inspector.appendChild(head);

    const facts = el("dl", { class: "facts" });
    const fact = (k: string, v: string): void => { const d = el("div"); d.append(el("dt", {}, k), el("dd", {}, v)); facts.appendChild(d); };
    fact(T.factCharges, int(c.n));
    fact(T.factGaps, int(c.dg));
    fact(T.factAmounts, int(c.da));
    fact(T.factMedian, money(c.median));
    fact(T.factBurst, int(c.burst.ts_min.length));
    fact(T.factHost, int(c.host_n));
    inspector.appendChild(facts);

    const fig = el("figure", { class: "comb-figure" });
    fig.appendChild(el("figcaption", {}, T.combCaption));
    const comb = buildComb(c);
    fig.appendChild(comb.root);
    const controls = el("div", { class: "playback", role: "group", "aria-label": T.playbackLabel });
    const play = el("button", { type: "button", class: "button icon-button", id: "play" });
    const back = el("button", { type: "button", class: "button icon-button", id: "step-back", "aria-label": T.stepBack });
    const fwd = el("button", { type: "button", class: "button icon-button", id: "step-forward", "aria-label": T.stepForward });
    const reset = el("button", { type: "button", class: "button icon-button", id: "reset", "aria-label": T.reset });
    back.innerHTML = icon("stepBack");
    fwd.innerHTML = icon("stepForward");
    reset.innerHTML = icon("reset");
    const rangeWrap = el("div", { class: "range-wrap" });
    const range = el("input", { type: "range", id: "step-range", min: "1", max: String(comb.steps), step: "1" });
    rangeWrap.append(el("label", { for: "step-range" }, T.stepLabel), range);
    controls.append(play, back, fwd, reset, rangeWrap);
    fig.appendChild(controls);
    const state = el("p", { class: "playstate", id: "playstate", "aria-live": "polite" });
    fig.appendChild(state);
    inspector.appendChild(fig);

    const n = String(comb.steps);
    const setPlay = (playing: boolean): void => {
      play.innerHTML = `${icon(playing ? "pause" : "play")}<span>${playing ? T.pause : T.play}</span>`;
    };
    let marking = false;
    const onStep = (i: number): void => {
      comb.show(i, marking);
      range.value = String(i + 1);
      range.setAttribute("aria-valuetext", T.stepValue(String(i + 1), n));
      back.setAttribute("aria-disabled", String(i === 0));
      fwd.setAttribute("aria-disabled", String(i === comb.steps - 1));
    };
    const onState = (s: PlayState): void => {
      marking = s !== "done";
      comb.show(playback!.position, marking);
      setPlay(s === "playing");
      const at = String(playback!.position + 1);
      state.textContent = s === "playing" ? T.statePlaying(at, n) : s === "paused" ? T.statePaused(at, n) : T.stateDone(n);
    };
    playback = new Playback(comb.steps, 120, onStep, onState);
    const pb = playback;
    const applyMotion = (): void => {
      play.hidden = reducedMotion.matches;
      if (reducedMotion.matches) pb.pause();
    };
    reducedMotion.addEventListener?.("change", applyMotion);
    applyMotion();
    setPlay(false);
    pb.jump(comb.steps - 1);
    state.textContent = reducedMotion.matches ? T.stateReduced(n) : T.stateIdle(n);
    const stepTo = (i: number): void => { pb.pause(); marking = true; pb.jump(i); state.textContent = T.statePaused(String(pb.position + 1), n); };
    play.addEventListener("click", () => (pb.playing ? pb.pause() : pb.play()));
    back.addEventListener("click", () => { if (back.getAttribute("aria-disabled") !== "true") stepTo(pb.position - 1); });
    fwd.addEventListener("click", () => { if (fwd.getAttribute("aria-disabled") !== "true") stepTo(pb.position + 1); });
    reset.addEventListener("click", () => stepTo(0));
    range.addEventListener("input", () => stepTo(Number(range.value) - 1));

    const lower = el("div", { class: "desk-lower" });
    const planeFig = el("figure", { class: "plane-figure" });
    planeFig.appendChild(buildPlane(c, ctx));
    planeFig.appendChild(el("figcaption", {}, T.planeCaption(int(ctx.units))));
    lower.appendChild(planeFig);

    const dec = el("section", { class: "decisions", "aria-labelledby": "decisions-title" });
    dec.appendChild(el("h4", { id: "decisions-title" }, T.decisionsTitle));
    dec.appendChild(decisionRows(c, MAIN_ARMS, ctx.units));
    dec.appendChild(el("p", { class: "rail-caption" }, T.railLabel(int(ctx.k))));
    const more = el("details");
    more.appendChild(el("summary", {}, T.otherArms));
    const moreBody = el("div", { class: "details-body" });
    moreBody.appendChild(decisionRows(c, OTHER_ARMS, ctx.units));
    more.appendChild(moreBody);
    dec.appendChild(more);
    dec.appendChild(el("p", { class: "small" }, c.venn_labels.length ? T.vennLine(c.venn_labels.join(" and ")) : T.vennNone));
    lower.appendChild(dec);
    inspector.appendChild(lower);

    const rows = el("details", { class: "statement-details" });
    rows.appendChild(el("summary", {}, T.statementSummary));
    const rowsBody = el("div", { class: "details-body" });
    rowsBody.appendChild(el("p", { class: "small" }, T.statementNote));
    const region = el("div", { class: "scroll-region statement-wrap", role: "region", "aria-label": T.statementSummary, tabindex: "0" });
    region.appendChild(statementTable(c, c.burst.ts_min.length));
    rowsBody.appendChild(region);
    rows.appendChild(rowsBody);
    inspector.appendChild(rows);

    const packet = el("div", { class: "packet" });
    const note = el("textarea", { id: "note", maxlength: String(NOTE_MAX), "aria-describedby": "note-help note-left" });
    note.value = prefs.notes[c.id] ?? "";
    const left = el("p", { class: "small", id: "note-left" }, T.noteLeft(int(NOTE_MAX - note.value.length)));
    note.addEventListener("input", () => {
      prefs.notes[c.id] = note.value;
      left.textContent = T.noteLeft(int(NOTE_MAX - note.value.length));
      save();
    });
    const exportBtn = el("button", { type: "button", class: "button primary", id: "export" });
    exportBtn.innerHTML = `${icon("download")}<span>${T.exportButton}</span>`;
    exportBtn.addEventListener("click", () => exportPacket(data, c, ctx.units, ctx.k, note.value));
    const row = el("div", { class: "packet-row" });
    row.append(exportBtn);
    packet.append(el("label", { for: "note" }, T.noteLabel), el("p", { class: "small", id: "note-help" }, T.noteHelp), note, left, row,
      el("p", { class: "small" }, T.exportHelp));
    inspector.appendChild(packet);
  }

  checkOutcome(current.outcome);
  renderCases(current.outcome);
  renderInspector();
  return { select };
}

function decisionRows(c: Case, arms: Arm[], units: number): HTMLUListElement {
  const list = el("ul", { class: "decision-rows" });
  const pos = (rank: number): string => `${((Math.log10(rank) / Math.log10(units)) * 100).toFixed(2)}%`;
  for (const arm of arms) {
    const a = c.arms[arm];
    const li = el("li");
    li.appendChild(el("span", { class: "code" }, arm));
    const body = el("div");
    body.appendChild(el("p", { class: "arm-name" }, ARM_NAME[arm]));
    const line = el("div", { class: "arm-line" });
    line.append(el("span", { class: `verdict ${inList(a.p)}` }, verdictText(a.p)), el("span", { class: "rank" }, rankText(c, arm, units)));
    body.appendChild(line);
    const lane = el("div", { class: "lane", "aria-hidden": "true" });
    const zone = el("span", { class: "zone" });
    zone.style.width = pos(100);
    const mark = el("span", { class: `pos m-${arm}` });
    mark.style.left = pos(a.above + 1);
    lane.append(zone, mark);
    body.appendChild(lane);
    li.appendChild(body);
    list.appendChild(li);
  }
  return list;
}

export function statementTable(c: Case, rows: number): HTMLTableElement {
  const table = el("table", { class: "statement" });
  const head = el("tr");
  for (const h of T.statementCols) head.appendChild(el("th", { scope: "col" }, h));
  table.appendChild(el("thead")).appendChild(head);
  const body = el("tbody");
  const seen = new Set<number>();
  const start = c.burst.start_minute_of_day;
  for (let i = 0; i < Math.min(rows, c.burst.ts_min.length); i++) {
    const tr = el("tr");
    tr.appendChild(el("td", {}, clock(start + c.burst.offsets[i])));
    tr.appendChild(el("td", {}, cents(c.burst.amount_cents[i])));
    const gapCell = el("td");
    if (i > 0) {
      const g = c.burst.gaps[i - 1];
      const span = el("span", seen.has(g) ? { class: "repeat" } : {}, int(g));
      gapCell.appendChild(span);
      seen.add(g);
    }
    tr.appendChild(gapCell);
    body.appendChild(tr);
  }
  table.appendChild(body);
  return table;
}

function exportPacket(data: StudyData, c: Case, units: number, k: number, note: string): void {
  const arms: Record<string, object> = {};
  for (const arm of Object.keys(c.arms) as Arm[]) {
    const a = c.arms[arm];
    arms[arm] = { rank: a.above + 1, tied: a.tied, p: a.p, in_top_k: a.p >= 0.5, score: a.score };
  }
  const tpl = data.templates[c.template];
  downloadJson(`review-packet-${c.id}.json`, {
    kind: "review packet",
    source: { replicates: data.sources.replicates },
    case: { id: c.id, replicate: c.replicate, plant: c.plant, template: c.template, paper_card: tpl.paper_card, outcome: c.outcome,
      host_key: c.host_key, host_n: c.host_n, day: c.day, n: c.n, dg: c.dg, da: c.da, median: c.median,
      burst: { ts_min: c.burst.ts_min, amount_cents: c.burst.amount_cents } },
    decisions: { k, units, population: data.settings.population, arms },
    note,
  }, data, data.packet_claims);
}
