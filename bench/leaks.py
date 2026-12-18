# SPDX-License-Identifier: AGPL-3.0-only
# SPDX-FileCopyrightText: 2026 ExtraTunnel (Someet Shende, Shivansh Dwivedi)
"""Print leaked gold spans for one tool/dataset/split (for building the engine on the DEV split only).

    python3 bench/leaks.py extratunnel_strict adversarial dev [filter] [max]
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import harness as H   # noqa: E402

tool, ds, split = sys.argv[1:4]
flt = sys.argv[4] if len(sys.argv) > 4 else ""
limit = int(sys.argv[5]) if len(sys.argv) > 5 else 40
if split != "dev" and not os.environ.get("ALLOW_HELDOUT"):
    sys.exit("refusing to list held-out leaks (never tune on the held-out split)")
preds, _ = H.read_preds(tool, ds, split)
shown = 0
for d in H.load(ds, split):
    if d["id"] not in preds:
        continue
    text = d["text"]
    m = H.mask_array(len(text), preds[d["id"]])
    for s in d["spans"]:
        key = "%s/%s/%s/%s" % (d.get("family", ""), d.get("sub", ""), d.get("style", ""), s["label"])
        if flt and flt not in key and flt != s.get("cat"):
            continue
        a, b = s["start"], s["end"]
        if any(text[i].isalnum() and not m[i] for i in range(a, b)):
            vis = "".join(ch if not m[i] else "█" for i, ch in enumerate(text))
            lo, hi = max(0, a - 50), min(len(text), b + 40)
            print("[%s] %r  ->  …%s…" % (key, text[a:b], vis[lo:hi].replace("\n", "⏎")))
            shown += 1
            if shown >= limit:
                sys.exit()
