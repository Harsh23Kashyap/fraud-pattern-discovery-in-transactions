"""Check claims.json against the files it cites. Exit 1 on any problem.

From the package root: python3 tools/check_claims.py
Checks: labels come from the evidence vocabulary; every evidence pointer resolves; every display value appears in its
claim's text and is recomputed from the source named in tools/claim-values.json; every number the site scanner would
read in a claim's text is covered by its display values.
"""
import json
import os
import re
import sys

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LABELS = {"proposed", "unrun", "authored diagnostic", "released-output replay", "actual local execution", "locally frozen",
          "separately implemented local validation", "clean rerun", "fresh reproduced", "locally QA checked",
          "awaiting personal execution", "awaiting deployment"}
# Same tokenizer as the toolkit's site claims scan, so a claim that passes here passes there.
NUMBER = re.compile(r"(?<![\w.#-])(\d{1,3}(?:,\d{3})+|\d+)(?:\.(\d+))?(%)?(?![\w-])")


def tokens(text):
    return {f"{m.group(1).replace(',', '')}.{m.group(2)}" if m.group(2) else m.group(1).replace(",", "") for m in NUMBER.finditer(text)}


def section(text, heading):
    m = re.search(rf"^(#+)\s*{re.escape(heading)}\s*$", text, re.M)
    if not m:
        raise LookupError(f"no heading '{heading}'")
    end = re.search(rf"^#{{1,{len(m.group(1))}}}\s", text[m.end():], re.M)
    return text[m.end(): m.end() + end.start()] if end else text[m.end():]


def resolve(ref):
    path, _, frag = ref.partition("#")
    full = os.path.join(PKG, path)
    if not os.path.isfile(full):
        raise LookupError(f"{path} not found")
    if not path.endswith(".json"):
        text = open(full, encoding="utf-8").read()
        return section(text, frag) if frag else text
    nodes = [json.load(open(full))]
    for part in [p for p in frag.split("/") if p] if frag else []:
        part = part.replace("~1", "/").replace("~0", "~")
        if part == "*":
            nodes = [v for n in nodes for v in (n.values() if isinstance(n, dict) else n)]
        else:
            nodes = [n[int(part)] if isinstance(n, list) else n[part] for n in nodes]
    return nodes if "*" in frag.split("/") else nodes[0]


def render(value, fmt, scale=1, agg=None):
    if agg == "max":
        value = max(value)
    if fmt == "len":
        return f"{len(value):,}"
    if fmt == "sum":
        return f"{sum(value.values()):,}"
    if fmt == "recip":
        return f"1/{round(1 / value):,}"
    if fmt == "hundreds":
        return f"{round(value * scale, -2):,.0f}"
    return fmt.format(value * scale if scale != 1 else value)


def main():
    claims = json.load(open(os.path.join(PKG, "claims.json")))["claims"]
    values = json.load(open(os.path.join(PKG, "tools", "claim-values.json")))
    problems, checked = [], 0
    ids = [c.get("id") for c in claims]
    problems += [f"duplicate claim id {i}" for i in sorted({i for i in ids if ids.count(i) > 1})]
    problems += [f"claim-values.json names unknown claim {i}" for i in values if i not in ids]
    for c in claims:
        cid, text, shown = c.get("id"), c.get("text", ""), c.get("display_values", [])
        for key in ("id", "text", "label", "evidence"):
            if not c.get(key):
                problems.append(f"{cid}: lacks {key}")
        problems += [f"{cid}: label '{lab}' is not in the evidence vocabulary" for lab in c.get("label", "").split("; ") if lab not in LABELS]
        for ref in c.get("evidence", []):
            try:
                resolve(ref)
            except (LookupError, KeyError, IndexError, ValueError) as exc:
                problems.append(f"{cid}: evidence {ref}: {exc}")
        cited = {ref.split("#")[0] for ref in c.get("evidence", [])}
        uncovered = tokens(text) - set().union(*[tokens(v) for v in shown]) if shown else tokens(text)
        problems += [f"{cid}: number {t} in the text is not in display_values" for t in sorted(uncovered)]
        entries = {e[0]: e for e in values.get(cid, [])}
        for shown_value in shown:
            if shown_value not in text:
                problems.append(f"{cid}: display value '{shown_value}' does not appear in the text")
            entry = entries.get(shown_value)
            if not entry:
                problems.append(f"{cid}: display value '{shown_value}' has no source in claim-values.json")
                continue
            _, ref, fmt, *rest = entry
            if ref.split("#")[0] not in cited:
                problems.append(f"{cid}: source {ref.split('#')[0]} of '{shown_value}' is not in the claim's evidence")
            try:
                source = resolve(ref)
                ok = shown_value in source if fmt == "text" else render(source, fmt, *rest) == shown_value
                detail = "" if fmt == "text" else f" (source gives '{render(source, fmt, *rest)}')"
            except (LookupError, KeyError, IndexError, ValueError, TypeError) as exc:
                ok, detail = False, f" ({exc})"
            checked += 1
            if not ok:
                problems.append(f"{cid}: display value '{shown_value}' does not match {ref}{detail}")
        problems += [f"{cid}: claim-values.json lists '{v}', which is not a display value" for v in entries if v not in shown]
    for p in problems:
        print("FAIL", p)
    print(f"{'FAIL' if problems else 'PASS'} claims check: {len(claims)} claims, {checked} display values checked, {len(problems)} problem(s)")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
