# SPDX-License-Identifier: AGPL-3.0-only
# SPDX-FileCopyrightText: 2026 ExtraTunnel (Someet Shende, Shivansh Dwivedi)
"""Does the independent checker accept what the sealer produces?

Seals every document of the chosen split in strict and smart mode and runs
certify.violations on the result. Any violation is a disagreement between the
two pieces of code: either the sealer let something through (a leak) or the
checker is stricter than the sealer (a request that would be blocked for nothing).

    app/.venv/bin/python bench/consistency.py [dev|heldout] [--show N]
"""
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "app"))
import harness as H                                         # noqa: E402
from extratunnel.engine.certify import violations          # noqa: E402
from extratunnel.engine.sealer import Policy, Sealer       # noqa: E402

split = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("-") else "dev"
show = int(sys.argv[sys.argv.index("--show") + 1]) if "--show" in sys.argv else 12
out = {}
for mode in ("strict", "smart"):
    policy = Policy(mode=mode, detector="off")
    for ds in H.DATASETS:
        docs = H.load(ds, split)
        blocked = total = 0
        examples = []
        t0 = time.time()
        for d in docs:
            total += 1
            sealed = Sealer(policy).seal(d["text"]).text
            bad = violations(sealed, policy)
            if bad:
                blocked += 1
                if len(examples) < show:
                    examples.append((d["id"], bad[:6]))
        if total:
            out["%s/%s" % (mode, ds)] = {"documents": total, "blocked_by_checker": blocked}
            print("%-7s %-30s %5d docs  blocked %4d  (%.1fs)" % (mode, ds, total, blocked, time.time() - t0))
            if split == "dev":
                for ex in examples:
                    print("      ", ex)
json.dump(out, open(os.path.join(H.RESULTS, "consistency_%s.json" % split), "w"), indent=1)
