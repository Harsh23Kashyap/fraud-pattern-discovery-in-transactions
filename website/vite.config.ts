import { readFileSync } from "node:fs";
import { defineConfig, type Plugin } from "vite";

interface Claim { id: string; text: string; label: string; evidence: string[]; display_values: string[] }

const escapeHtml = (s: string): string => s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");

// Claim sentences are written into the HTML at build time from ../claims.json, so the static page carries them word
// for word; build/check_projection.py compares every one back.
function claimsIntoHtml(): Plugin {
  const claims = new Map<string, Claim>(
    (JSON.parse(readFileSync(new URL("../claims.json", import.meta.url), "utf8")).claims as Claim[]).map((c) => [c.id, c]),
  );
  return {
    name: "claims-into-html",
    transformIndexHtml(html) {
      const used: string[] = [];
      let out = html.replace(/<(\w+)([^>]*?)\sdata-claim="(C\d+)"([^>]*)><\/\1>/g, (_m, tag: string, pre: string, id: string, post: string) => {
        const claim = claims.get(id);
        if (!claim) throw new Error(`index.html names ${id}, which claims.json does not have`);
        if (!used.includes(id)) used.push(id);
        return `<${tag}${pre} data-claim="${id}"${post}>${escapeHtml(claim.text)}</${tag}>`;
      });
      const value = (ref: string): string => {
        const [id, index] = ref.split(":");
        const shown = claims.get(id)?.display_values[Number(index)];
        if (shown === undefined) throw new Error(`index.html names value ${ref}, which claims.json does not have`);
        if (!used.includes(id)) used.push(id);
        return shown;
      };
      out = out.replace(/<(\w+)([^>]*?)\sdata-value="(C\d+:\d+)"([^>]*)><\/\1>/g, (_m, tag: string, pre: string, ref: string, post: string) =>
        `<${tag}${pre} data-value="${ref}"${post}>${escapeHtml(value(ref))}</${tag}>`);
      out = out.replace(/\sdata-share="(C\d+:\d+)"/g, (_m, ref: string) => ` data-share="${ref}" style="--share: ${escapeHtml(value(ref))}"`);
      const rows = used
        .sort((a, b) => Number(a.slice(1)) - Number(b.slice(1)))
        .map((id) => {
          const c = claims.get(id)!;
          const files = c.evidence.map((e) => `<li><code>${escapeHtml(e)}</code></li>`).join("");
          return `<tr><th scope="row">${id}</th><td>${escapeHtml(c.label)}</td><td><ul class="evidence-files">${files}</ul></td></tr>`;
        })
        .join("");
      out = out.replace(/<tbody data-evidence-rows><\/tbody>/, `<tbody data-evidence-rows>${rows}</tbody>`);
      return out;
    },
  };
}

// SITE_BASE is the path the host serves the site under, set at deploy time.
export default defineConfig({
  base: process.env.SITE_BASE ?? "./",
  plugins: [claimsIntoHtml()],
  build: { outDir: "dist", emptyOutDir: true, assetsInlineLimit: 0, rollupOptions: { input: { main: "index.html", notfound: "404.html" } } },
  server: { host: "127.0.0.1" },
  preview: { host: "127.0.0.1" },
});
