import type { StudyData } from "./data";

// Every export carries provenance so tools/check_review_packet.py can tie it back to the exact data and claims.
export function downloadJson(filename: string, payload: object, data: StudyData, claimIds: string[]): void {
  const body = { schema: 1, package_version: data.package_version, data_sha256: data.data_sha256, claim_ids: claimIds, exported_at: new Date().toISOString(), ...payload };
  const blob = new Blob([JSON.stringify(body, null, 1)], { type: "application/json" });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  window.setTimeout(() => URL.revokeObjectURL(a.href), 4000);
}
