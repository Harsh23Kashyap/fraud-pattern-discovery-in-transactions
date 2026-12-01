// Loads public/data.json, which build/project_data.py writes from validated results only.
export type Arm = "A1" | "A2" | "A3" | "B1" | "B2" | "B3";
export type Outcome = "both" | "A1 only" | "B2 only" | "neither";
export const ARMS: Arm[] = ["A1", "A2", "A3", "B1", "B2", "B3"];
export const OUTCOMES: Outcome[] = ["both", "A1 only", "B2 only", "neither"];

export interface Claim { id: string; text: string; label: string; evidence: string[]; display_values: string[] }

export interface ArmRecord { score: number; above: number; tied: number; p: number }

export interface Case {
  id: string;
  replicate: number;
  plant: number;
  template: "T1" | "T2" | "T3";
  outcome: Outcome;
  host_key: number;
  host: { user: number; card: number; year: number; month: number };
  host_n: number;
  day: number;
  n: number;
  dg: number;
  da: number;
  median: number;
  burst: { ts_min: number[]; amount_cents: number[]; start_minute_of_day: number; offsets: number[]; gaps: number[]; distinct_running: number[] };
  arms: Record<Arm, ArmRecord>;
  venn_labels: string[];
}

export interface Context {
  units: number;
  k: number;
  n_p99: number;
  mgt_line: { C: number; theta: number };
  kth_score: Record<Arm, number>;
  plants: [number, number][];
}

export interface StudyData {
  schema: number;
  package_version: string;
  data_sha256: string;
  claims: Claim[];
  sources: Record<string, { path: string; sha256: string; [key: string]: unknown }>;
  settings: { k: number; population: string; replicates: number; planted_units: number };
  recall_points: Record<Arm, number>;
  templates: Record<string, { paper_card: string; paper_label: string; paper_figure: string }>;
  selection_rule: string;
  packet_claims: string[];
  contexts: Record<string, Context>;
  cases: Case[];
}

export class DataError extends Error {}

function checkShape(data: StudyData): void {
  const ok = data && data.schema === 1 && Array.isArray(data.claims) && data.claims.length > 0 && Array.isArray(data.cases)
    && data.cases.length > 0 && typeof data.data_sha256 === "string" && data.contexts && data.recall_points;
  if (!ok) throw new DataError("The file did not have the fields this page expects.");
  for (const c of data.cases) {
    const ctx = data.contexts[String(c.replicate)];
    const lengths = c.burst && c.burst.ts_min.length === c.burst.amount_cents.length && c.burst.gaps.length === c.burst.ts_min.length - 1;
    if (!ctx || !lengths || !ARMS.every((a) => c.arms && c.arms[a]) || !OUTCOMES.includes(c.outcome)) {
      throw new DataError("A saved case in the file was incomplete.");
    }
  }
  for (const o of OUTCOMES) {
    if (!data.cases.some((c) => c.outcome === o)) throw new DataError("The file was missing a group of cases.");
  }
}

export async function loadData(): Promise<StudyData> {
  let res: Response;
  try {
    res = await fetch(new URL("data.json", document.baseURI), { cache: "no-store" });
  } catch {
    throw new DataError("The request for the saved results failed; the connection may be offline.");
  }
  if (!res.ok) throw new DataError(`The server answered with status ${res.status}.`);
  let data: StudyData;
  try {
    data = (await res.json()) as StudyData;
  } catch {
    throw new DataError("The file arrived but was not valid JSON.");
  }
  checkShape(data);
  return data;
}

export function claim(data: StudyData, id: string): Claim {
  const c = data.claims.find((x) => x.id === id);
  if (!c) throw new DataError(`Claim ${id} is missing from the file.`);
  return c;
}

export function shown(data: StudyData, id: string, index: number): string {
  const v = claim(data, id).display_values[index];
  if (v === undefined) throw new DataError(`Claim ${id} has no value ${index}.`);
  return v;
}
