# SPDX-License-Identifier: AGPL-3.0-only
# SPDX-FileCopyrightText: 2026 ExtraTunnel (Someet Shende, Shivansh Dwivedi)
"""Speed and memory of sealing, measured on its own (one process, nothing else timed).

    app/.venv/bin/python bench/latency.py            # writes bench/results/latency.json

Cases: a 2,000-word business prompt (the PRD case), and 100 KB / 400 KB of mixed agent traffic
(prose, code, CSV, logs). Each is timed warm, best and median of several runs, for the name-model
settings off / fast / accurate / auto. Peak memory is the resident set of a fresh process that
loads the engine with that setting and seals the 2,000-word prompt.

The machine's load average is recorded with the numbers: these are wall-clock times and they
are only as good as the machine was quiet.
"""
import json
import os
import resource
import statistics
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "app"))
import harness as H                                        # noqa: E402
from extratunnel.engine.certify import violations         # noqa: E402
from extratunnel.engine.sealer import Policy, Sealer      # noqa: E402


def prompt_2000_words():
    words = []
    for d in H.load("gretel_finance", "dev") + H.load("nemotron_pii", "dev"):
        if d.get("lang", "en") == "en" and "|" not in d["text"] and "<" not in d["text"]:
            words += d["text"].split()
        if len(words) >= 2000:
            break
    return " ".join(words[:2000])


def agent_text(size):
    parts, n, i = [], 0, 0
    docs = H.load("adversarial", "dev")
    tool = [d["text"] for d in docs if d["family"] in ("tool", "code", "benign", "agent")]
    prose = [d["text"] for d in H.load("nemotron_pii", "dev")]
    while n < size:
        t = tool[i % len(tool)] if i % 3 else prose[i % len(prose)]
        parts.append(t)
        n += len(t) + 2
        i += 1
    return "\n\n".join(parts)[:size]


def timed(policy, text, runs):
    s = Sealer(policy)
    s.seal(text[:3000])
    times, res = [], None
    for _ in range(runs):
        t = time.perf_counter()
        res = Sealer(policy).seal(text)
        times.append((time.perf_counter() - t) * 1000)
    t = time.perf_counter()
    violations(res.text, policy)
    check_ms = (time.perf_counter() - t) * 1000
    return {"best_ms": round(min(times)), "median_ms": round(statistics.median(times)), "runs": runs,
            "detector": res.detector, "detector_ms": round(res.detector_ms), "handles": len(res.spans),
            "checker_ms": round(check_ms)}


def child(mode, detector):
    """Fresh process: load, seal the 2,000-word prompt once, report peak memory."""
    text = prompt_2000_words()
    Sealer(Policy(mode=mode, detector=detector, detector_max_ms=0)).seal(text)
    rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    print(json.dumps({"peak_rss_mb": round(rss / (1024.0 * 1024.0) if sys.platform == "darwin" else rss / 1024.0)}))


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "--child":
        return child(sys.argv[2], sys.argv[3])
    out = {"machine": {"platform": sys.platform, "cpus": os.cpu_count(), "load_average_at_start": [round(x, 1) for x in os.getloadavg()]},
           "cases": {}, "memory": {}}
    p2k = prompt_2000_words()
    a100, a400 = agent_text(100_000), agent_text(400_000)
    plan = [("prompt_2000_words", p2k, "strict", 5), ("prompt_2000_words", p2k, "smart", 5),
            ("agent_100kb", a100, "smart", 3), ("agent_100kb", a100, "strict", 3),
            ("agent_400kb", a400, "smart", 2), ("agent_400kb", a400, "strict", 2)]
    for name, text, mode, runs in plan:
        for det in ("off", "fast", "accurate", "auto"):
            if det == "accurate" and len(text) > 150_000:
                continue
            policy = Policy(mode=mode, detector=det, detector_max_ms=0 if det != "auto" else 4000)
            r = timed(policy, text, runs if det != "accurate" else max(1, runs // 2))
            r["chars"], r["words"] = len(text), len(text.split())
            out["cases"]["%s|%s|%s" % (name, mode, det)] = r
            print("%-18s %-7s %-9s best %6d ms  median %6d ms  model %6d ms  [%s]  %d handles" % (
                name, mode, det, r["best_ms"], r["median_ms"], r["detector_ms"], r["detector"], r["handles"]), flush=True)
    for det in ("off", "fast", "accurate"):
        proc = subprocess.run([sys.executable, os.path.abspath(__file__), "--child", "strict", det], capture_output=True, text=True)
        try:
            out["memory"][det] = json.loads(proc.stdout.strip().splitlines()[-1])["peak_rss_mb"]
        except Exception:
            out["memory"][det] = None
        print("peak memory, name model %-9s %s MB" % (det, out["memory"][det]), flush=True)
    out["machine"]["load_average_at_end"] = [round(x, 1) for x in os.getloadavg()]
    json.dump(out, open(os.path.join(H.RESULTS, "latency.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
