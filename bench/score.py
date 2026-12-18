# SPDX-License-Identifier: AGPL-3.0-only
# SPDX-FileCopyrightText: 2026 ExtraTunnel (Someet Shende, Shivansh Dwivedi)
"""Score every tool that has predictions and write the machine-readable summary.

    python3 bench/score.py                 # held-out split -> bench/results/summary.json
    python3 bench/score.py --split dev     # dev split      -> bench/results/summary_dev.json
    python3 bench/score.py --show adversarial   # also print one dataset's table

Tools that could not be installed or run are listed from bench/results/not_run.json
with the reason; they get no numbers.
"""
from __future__ import annotations

import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import harness as H     # noqa: E402


def build(split):
    tools = []
    sample_ids = set()
    sample_path = os.path.join(H.DATA, "heldout_sample.jsonl")
    if split == "heldout" and os.path.exists(sample_path):
        sample_ids = {json.loads(line)["id"] for line in open(sample_path, encoding="utf-8")}
    docs_by_ds = {ds: H.load(ds, split) for ds in H.DATASETS}
    if not os.path.isdir(H.PREDS):
        return tools
    for tool in sorted(os.listdir(H.PREDS)):
        meta_path = os.path.join(H.PREDS, tool, "meta.json")
        if not os.path.exists(meta_path):
            continue
        meta = json.load(open(meta_path))
        entry = {"id": tool, "name": meta.get("name", tool), "version": meta.get("version"), "kind": meta.get("kind"),
                 "install_ok": meta.get("install_ok", True), "notes": meta.get("notes", ""),
                 "peak_rss_mb": meta.get("peak_rss_mb"), "install_mb": meta.get("install_mb"), "metrics": {}}
        sample_docs, sample_preds = [], {}
        for ds, docs in docs_by_ds.items():
            preds, _ = H.read_preds(tool, ds, split)
            if preds is None:
                continue
            m = H.score(docs, preds)
            run = (meta.get("runs") or {}).get("%s_%s" % (ds, split), {})
            m["ms_per_1k_chars"] = run.get("ms_per_1k_chars")
            m["ms_per_doc"] = run.get("ms_per_doc")
            m["errors"] = run.get("errors", 0)
            m["coverage"] = "full" if m["docs"] == len(docs) else "%d of %d documents" % (m["docs"], len(docs))
            entry["metrics"][ds] = m
            for d in docs:
                if d["id"] in sample_ids and d["id"] in preds:
                    sample_docs.append(d)
                    sample_preds[d["id"]] = preds[d["id"]]
        if sample_docs:
            m = H.score(sample_docs, sample_preds)
            m["coverage"] = "full" if len(sample_docs) == len(sample_ids) else "%d of %d documents" % (len(sample_docs), len(sample_ids))
            entry["metrics"]["heldout_sample"] = m
        if entry["metrics"]:
            tools.append(entry)
    not_run = os.path.join(H.RESULTS, "not_run.json")
    if os.path.exists(not_run):
        for item in json.load(open(not_run)):
            if not any(t["name"] == item["name"] for t in tools):
                tools.append(dict(item, install_ok=False, metrics={}))
    return tools


def show(tools, ds):
    cats = sorted({c for t in tools for c in (t["metrics"].get(ds) or {}).get("by_category", {})})
    print("\n%s: leak rate %% by category (spans not fully masked)" % ds)
    print("%-44s %7s %7s %7s %7s  %s" % ("tool", "direct", "dir-fw", "all", "over%", "  ".join("%-9s" % c[:9] for c in cats)))
    for t in tools:
        m = t["metrics"].get(ds)
        if not m:
            continue
        row = "%-44s %7s %7s %7s %7s  " % (t["name"][:44], m["direct_identifiers"]["leak_rate_pct"],
                                         m["direct_identifiers"]["leak_rate_excl_form_words_pct"], m["all"]["leak_rate_pct"], m["over_masking_pct"])
        row += "  ".join("%-9s" % (m["by_category"].get(c, {}).get("leak_rate_pct", "-")) for c in cats)
        print(row)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", default="heldout")
    ap.add_argument("--show", nargs="*", default=[])
    ap.add_argument("--groups", action="store_true", help="print adversarial groups")
    ap.add_argument("--tools", nargs="*")
    args = ap.parse_args()
    tools = build(args.split)
    out = os.path.join(H.RESULTS, "summary.json" if args.split == "heldout" else "summary_%s.json" % args.split)
    payload = {"schema": "extratunnel-bench/1", "split": args.split,
               "definitions": {"leak_rate_pct": "gold private spans with at least one letter or digit left unmasked, percent",
                               "leak_rate_excl_form_words_pct": "the same, not counting spans where the only thing left visible is a company-form word (Inc, Ltd, Corporation ...), an honorific (Mr, Dr ...), 'the/of/and' or a single letter",
                               "char_recall_pct": "letters and digits inside gold spans that were masked, percent",
                               "over_masking_pct": "tokens outside every gold span that were masked, percent",
                               "direct_identifiers": "categories " + ", ".join(H.DIRECT),
                               "ms_per_1k_chars": "wall time per 1,000 input characters after warm-up, one process"},
               "tools": tools}
    os.makedirs(H.RESULTS, exist_ok=True)
    json.dump(payload, open(out, "w"), indent=1, ensure_ascii=False)
    print("wrote", os.path.relpath(out), "-", len(tools), "tools")
    shown = [t for t in tools if t.get("metrics") and (not args.tools or t.get("id") in args.tools)]
    for ds in args.show:
        show(shown, ds)
    if args.groups:
        for t in shown:
            g = (t["metrics"].get("adversarial") or {}).get("by_adversarial_group")
            if g:
                print("\n%s: adversarial groups with leaks" % t["name"])
                for k, v in g.items():
                    if v["leaked"]:
                        print("   %-44s %6.1f%%  (%d/%d)" % (k, v["leak_rate_pct"], v["leaked"], v["spans"]))


if __name__ == "__main__":
    main()
