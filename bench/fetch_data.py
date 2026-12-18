# SPDX-License-Identifier: AGPL-3.0-only
# SPDX-FileCopyrightText: 2026 ExtraTunnel (Someet Shende, Shivansh Dwivedi)
"""Fetch small samples of public labelled PII datasets through the Hugging Face
datasets-server `rows` API (no full download). Output: bench/data/raw/<name>.jsonl

    python3 bench/fetch_data.py

Licences (checked on the hub, 24 Nov 2026) are recorded in bench/RESULTS.md.
"""
from __future__ import annotations

import json
import os
import sys
import time
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, "data", "raw")
API = "https://datasets-server.huggingface.co/rows"

# (file name, dataset, config, split, first offset, rows wanted)
PLAN = [
    ("gretel_finance_test", "gretelai/synthetic_pii_finance_multilingual", "default", "test", 0, 2500),
    ("gretel_finance_train", "gretelai/synthetic_pii_finance_multilingual", "default", "train", 0, 1200),
    ("nemotron_test", "nvidia/Nemotron-PII", "default", "test", 0, 1500),
    ("nemotron_train", "nvidia/Nemotron-PII", "default", "train", 0, 800),
    ("ai4privacy_500k_val", "ai4privacy/open-pii-masking-500k-ai4privacy", "default", "validation", 0, 4000),
    ("ai4privacy_500k_train", "ai4privacy/open-pii-masking-500k-ai4privacy", "default", "train", 0, 2500),
]


def get(dataset, config, split, offset, length):
    q = urllib.parse.urlencode({"dataset": dataset, "config": config, "split": split,
                                "offset": offset, "length": length})
    req = urllib.request.Request(API + "?" + q, headers={"User-Agent": "pii-bench-fetch/1.0"})
    for attempt in range(6):
        try:
            with urllib.request.urlopen(req, timeout=60) as fh:
                return json.load(fh)
        except Exception as exc:          # rate limit or transient failure
            wait = 4 * (attempt + 1)
            print("  retry in %ds (%s)" % (wait, str(exc)[:80]), file=sys.stderr)
            time.sleep(wait)
    raise RuntimeError("could not fetch %s %s %d" % (dataset, split, offset))


def main(only=None):
    os.makedirs(RAW, exist_ok=True)
    for name, dataset, config, split, start, want in PLAN:
        if only and name not in only:
            continue
        path = os.path.join(RAW, name + ".jsonl")
        if os.path.exists(path) and sum(1 for _ in open(path, encoding="utf-8")) >= want * 0.9:
            print("have", name)
            continue
        rows, offset = [], start
        while len(rows) < want:
            page = get(dataset, config, split, offset, min(100, want - len(rows)))
            got = [r["row"] for r in page.get("rows", [])]
            if not got:
                break
            rows += got
            offset += len(got)
            time.sleep(0.4)
        with open(path, "w", encoding="utf-8") as fh:
            for r in rows:
                fh.write(json.dumps(r, ensure_ascii=False) + "\n")
        print("wrote", name, len(rows))


if __name__ == "__main__":
    main(sys.argv[1:])
