# SPDX-License-Identifier: AGPL-3.0-only
# SPDX-FileCopyrightText: 2026 ExtraTunnel (Someet Shende, Shivansh Dwivedi)
"""Scores every tool on the industry scenario set: leak rate per industry, and precision / recall / F1 per entity category.

    python3 bench/industry_report.py      -> bench/results/industry.json (and a table on stdout)

Recall: a labelled value counts as found only when every letter and digit in it is hidden (the leak rule in harness.py).
Precision: a predicted span counts as right when it overlaps a labelled value. In this set every private value is
labelled, so a span that overlaps none hid text that was not private.
"""
from __future__ import annotations

import collections
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import harness as H     # noqa: E402

TOOLS = ["extratunnel_cloud", "extratunnel_cloud_strict", "extratunnel_strict", "extratunnel_smart", "gliner_pii_edge", "presidio", "spacy_ner", "scrubadub_tool", "regex_baseline"]


def main():
    docs = H.load("industry", "heldout")
    out = {"dataset": "data/industry_heldout.jsonl", "documents": len(docs), "labelled_values": sum(len(d["spans"]) for d in docs), "tools": {}}
    for tool in TOOLS:
        preds, _ = H.read_preds(tool, "industry", "heldout")
        if preds is None:
            continue
        meta = json.load(open(os.path.join(H.PREDS, tool, "meta.json")))
        ind = collections.defaultdict(lambda: [0, 0])
        cat = collections.defaultdict(lambda: {"gold": 0, "found": 0})
        tp_pred = fp_pred = 0
        fp_examples = []
        for d in docs:
            spans = preds.get(d["id"], [])
            text = d["text"]
            m = H.mask_array(len(text), spans)
            for s in d["spans"]:
                seg = text[s["start"]:s["end"]]
                hidden = all(m[s["start"] + i] or not ch.isalnum() for i, ch in enumerate(seg))
                ind[d["industry"]][0] += 1
                ind[d["industry"]][1] += 0 if hidden else 1
                cat[s["cat"]]["gold"] += 1
                cat[s["cat"]]["found"] += 1 if hidden else 0
            for p in spans:
                a, b = int(p[0]), int(p[1])
                if any(a < s["end"] and b > s["start"] for s in d["spans"]):
                    tp_pred += 1
                else:
                    fp_pred += 1
                    if len(fp_examples) < 12:
                        fp_examples.append(text[a:b])
        gold = sum(v["gold"] for v in cat.values())
        found = sum(v["found"] for v in cat.values())
        p = tp_pred / max(1, tp_pred + fp_pred)
        r = found / max(1, gold)
        out["tools"][tool] = {
            "name": meta.get("name"), "version": meta.get("version"),
            "precision_pct": round(100 * p, 1), "recall_pct": round(100 * r, 1), "f1_pct": round(200 * p * r / max(1e-9, p + r), 1),
            "leak_pct": round(100 * (gold - found) / max(1, gold), 1),
            "ms_per_1k_chars": (meta.get("runs") or {}).get("industry_heldout", {}).get("ms_per_1k_chars"),
            "by_industry_leak_pct": {k: round(100 * v[1] / v[0], 1) for k, v in sorted(ind.items())},
            "by_category_recall_pct": {k: round(100 * v["found"] / v["gold"], 1) for k, v in sorted(cat.items())},
            "false_positive_examples": fp_examples,
        }
    json.dump(out, open(os.path.join(H.RESULTS, "industry.json"), "w"), indent=1, ensure_ascii=False)
    inds = sorted({d["industry"] for d in docs})
    print("tool".ljust(20), "P".rjust(6), "R".rjust(6), "F1".rjust(6), " | leak% " + " ".join(i[:8].rjust(8) for i in inds))
    for t, v in out["tools"].items():
        print(t[:20].ljust(20), *("%6.1f" % v[k] for k in ("precision_pct", "recall_pct", "f1_pct")), " |      ", " ".join("%8.1f" % v["by_industry_leak_pct"][i] for i in inds))
    cats = sorted({s["cat"] for d in docs for s in d["spans"]})
    print("\nrecall by category\n" + "tool".ljust(20) + " ".join(c[:9].rjust(9) for c in cats))
    for t, v in out["tools"].items():
        print(t[:20].ljust(20) + " ".join("%9.1f" % v["by_category_recall_pct"].get(c, 0) for c in cats))


if __name__ == "__main__":
    main()
