import "./fonts.css";
import "./base.css";
import "./site.css";
import { DataError, loadData } from "./data";
import { T } from "./copy";
import { mountDesk, type Desk } from "./desk";
import { renderExample } from "./example";
import { renderRecall } from "./recall";

const status = document.querySelector<HTMLElement>("#status")!;
const errorBox = document.querySelector<HTMLElement>("#error")!;
const errorDetail = document.querySelector<HTMLElement>("#error-detail")!;
const example = document.querySelector<HTMLElement>("#example")!;
const exampleSub = document.querySelector<HTMLElement>("#example-sub")!;
const app = document.querySelector<HTMLElement>("#app")!;
const wait = document.querySelector<HTMLElement>("#desk-wait")!;
const recall = document.querySelector<HTMLElement>("#recall-chart")!;
const DEFAULT_EXAMPLE = "r1p2";

function caseFromHash(): string | undefined {
  const m = /^#case=(r\d+p\d+)$/.exec(location.hash);
  return m ? m[1] : undefined;
}

async function start(again = false): Promise<void> {
  status.hidden = false;
  status.setAttribute("aria-busy", "true");
  status.textContent = again ? T.retrying : T.loading;
  errorBox.hidden = true;
  try {
    const data = await loadData();
    const wanted = caseFromHash();
    const desk: Desk = mountDesk(app, data, wanted);
    const shownCase = data.cases.find((c) => c.id === DEFAULT_EXAMPLE) ?? data.cases.find((c) => c.outcome === "A1 only")!;
    renderExample(example, exampleSub, data, shownCase, (id) => {
      desk.select(id, true);
      document.querySelector("#desk")?.scrollIntoView({ block: "start" });
    });
    renderRecall(recall, data);
    example.hidden = false;
    wait.hidden = true;
    app.hidden = false;
    app.setAttribute("data-ready", "");
    status.setAttribute("aria-busy", "false");
    status.textContent = T.loaded;
    status.hidden = true;
    if (wanted && data.cases.some((c) => c.id === wanted)) document.querySelector("#desk")?.scrollIntoView({ block: "start" });
  } catch (err) {
    status.setAttribute("aria-busy", "false");
    status.textContent = "";
    errorDetail.textContent = err instanceof DataError ? err.message : "Something in the page failed while drawing the saved results.";
    errorBox.hidden = false;
  }
}

document.querySelector("#retry")!.addEventListener("click", () => void start(true));
window.addEventListener("beforeprint", () => document.querySelectorAll("details").forEach((d) => { d.dataset.wasOpen = String(d.open); d.open = true; }));
window.addEventListener("afterprint", () => document.querySelectorAll("details").forEach((d) => { d.open = d.dataset.wasOpen === "true"; }));
void start();
