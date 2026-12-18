#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# SPDX-FileCopyrightText: 2026 ExtraTunnel (Someet Shende, Shivansh Dwivedi)
"""The quick check: standard library only, a few seconds, no network.

    python3 bench/check.py

1. Every data file in bench/data/ parses, has unique ids, and every labelled span lies inside its text.
2. The regex baseline (bench/runners/regex_baseline.py) is run again on the held-out sample and scored with the
   same harness, and the result must equal the numbers recorded in bench/results/summary.json. That shows the
   harness, the data and the recorded results agree. Rerunning the other tools needs their own installs: see
   bench/README.md and bench/run_december.sh.
"""
from __future__ import annotations

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import harness as H                      # noqa: E402
from runners import regex_baseline       # noqa: E402


def check_data() -> int:
    problems = 0
    for name in sorted(os.listdir(H.DATA)):
        if not name.endswith(".jsonl"):
            continue
        ids, rows = set(), 0
        with open(os.path.join(H.DATA, name), encoding="utf-8") as fh:
            for n, line in enumerate(fh, 1):
                d = json.loads(line)
                rows += 1
                text = d.get("text")
                if not isinstance(text, str) or d.get("id") in ids:
                    print(f"  {name}:{n}: missing text or duplicate id {d.get('id')!r}")
                    problems += 1
                ids.add(d.get("id"))
                for s in d.get("spans", []):
                    if not (0 <= s["start"] < s["end"] <= len(text)) or not s.get("label"):
                        print(f"  {name}:{n}: span {s} is outside the text or has no label")
                        problems += 1
        print(f"  {name:45s} {rows:5d} documents")
    return problems


def check_baseline() -> int:
    # The same documents score.py uses for the sample: the held-out rows (with their span categories) whose ids are
    # listed in heldout_sample.jsonl.
    ids = {json.loads(line)["id"] for line in open(os.path.join(H.DATA, "heldout_sample.jsonl"), encoding="utf-8")}
    docs = [d for ds in H.DATASETS for d in H.load(ds, "heldout") if d["id"] in ids]
    regex_baseline.setup()
    preds = {d["id"]: [list(s) for s in regex_baseline.mask(d["text"])] for d in docs}
    got = H.score(docs, preds)
    summary = json.load(open(os.path.join(H.RESULTS, "summary.json"), encoding="utf-8"))
    recorded = next(t for t in summary["tools"] if t.get("id") == "regex_baseline")["metrics"]["heldout_sample"]
    problems = 0
    for key in ("docs", "chars", "all", "direct_identifiers", "over_masking_pct"):
        if got[key] != recorded[key]:
            print(f"  {key}: got {got[key]}, recorded {recorded[key]}")
            problems += 1
    d = got["direct_identifiers"]
    print(f"  regex baseline on the held-out sample: {got['docs']} documents, direct identifiers leaked "
          f"{d['leak_rate_pct']}% ({d['leaked']} of {d['spans']}), over-masking {got['over_masking_pct']}%")
    return problems


def main() -> int:
    print("Data files:")
    bad = check_data()
    print("Recorded results reproduce:")
    bad += check_baseline()
    print("OK" if not bad else f"FAILED: {bad} problem(s)")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
