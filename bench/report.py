# SPDX-License-Identifier: AGPL-3.0-only
# SPDX-FileCopyrightText: 2026 ExtraTunnel (Someet Shende, Shivansh Dwivedi)
"""Build bench/RESULTS.md from the machine-readable results.

    python3 bench/report.py

Reads bench/results/summary.json (held-out), model_select.json, latency.json, usefulness.json,
consistency_heldout.json and not_run.json, and the hand-written notes in bench/results/notes.md
(the "where ExtraTunnel loses" list). Every number in the tables comes from those files.
"""
from __future__ import annotations

import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "results")

DATASET_TITLES = {
    "adversarial": "Adversarial suite (ours, synthetic)",
    "gretel_finance": "Gretel synthetic financial documents, English",
    "nemotron_pii": "NVIDIA Nemotron-PII, US English",
    "ai4privacy_500k": "ai4privacy open-pii-masking-500k, English",
    "gretel_finance_multilingual": "Gretel financial documents, German / Spanish / Swedish / Italian / Dutch / French",
    "ai4privacy_500k_multilingual": "ai4privacy 500k, French / Spanish / German / Italian / Hindi / Telugu / Dutch",
    "heldout_sample": "Held-out sample (715 documents drawn from the four English sets)",
}
ORDER = ["extratunnel_strict", "extratunnel_smart", "extratunnel_strict_accurate", "extratunnel_strict_nomodel",
         "extratunnel_smart_nomodel", "extratunnel_prototype"]
CATS = ["PERSON", "ORG", "LOCATION", "ADDRESS", "EMAIL", "PHONE", "GOV_ID", "FINANCIAL_ID", "OTHER_ID", "SECRET", "NETWORK",
        "USERNAME", "CRYPTO", "DATE", "AMOUNT", "TIME", "ATTRIBUTE"]


def load(name, default=None):
    path = os.path.join(RES, name)
    if not os.path.exists(path):
        return default
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def pct(v):
    return "–" if v is None else ("%.1f%%" % v)


def table(header, rows):
    out = ["| " + " | ".join(header) + " |", "| " + " | ".join("---" for _ in header) + " |"]
    out += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return "\n".join(out)


def sort_tools(tools):
    def key(t):
        return (ORDER.index(t["id"]) if t.get("id") in ORDER else len(ORDER), t["name"])
    return sorted([t for t in tools if t.get("metrics")], key=key)


def overview(tools, ds):
    rows = []
    for t in tools:
        m = t["metrics"].get(ds)
        if not m:
            continue
        d, a = m["direct_identifiers"], m["all"]
        rows.append([t["name"], "%d / %d" % (d["leaked"], d["spans"]), pct(d["leak_rate_pct"]), pct(d["leak_rate_excl_form_words_pct"]),
                     pct(d["char_recall_pct"]), pct(a["leak_rate_pct"]), pct(m["over_masking_pct"]),
                     m.get("coverage", "full")])
    return table(["Tool", "Direct identifiers leaked", "Leak rate", "Leak rate, form words excluded", "Characters masked",
                  "Leak rate, all labels", "Over-masking", "Documents"], rows)


def by_category(tools, ds):
    cats = [c for c in CATS if any(c in (t["metrics"].get(ds) or {}).get("by_category", {}) for t in tools)]
    rows = []
    for t in tools:
        m = t["metrics"].get(ds)
        if not m:
            continue
        rows.append([t["name"]] + [pct(m["by_category"].get(c, {}).get("leak_rate_pct")) for c in cats])
    counts = next((t["metrics"][ds]["by_category"] for t in tools if ds in t["metrics"]), {})
    head = ["Tool"] + ["%s (%d)" % (c, max((t["metrics"][ds]["by_category"].get(c, {}).get("spans", 0) for t in tools if ds in t["metrics"]), default=0)) for c in cats]
    return table(head, rows)


def adversarial_groups(tools):
    ds = "adversarial"
    groups = [("family:names", "Names, as typed"), ("family:names|lower", "Names, lowercase"), ("family:names|upper", "Names, capitals"),
              ("names/person_ordinary", "People with ordinary-word names, typed"), ("names/person_ordinary|lower", "…lowercase"),
              ("names/person_unusual", "People with uncommon names, typed"), ("names/person_unusual|lower", "…lowercase"),
              ("names/org_ordinary", "Companies made of ordinary words, typed"), ("names/org_ordinary|lower", "…lowercase"),
              ("names/org_unusual", "Companies with uncommon names, typed"), ("names/org_unusual|lower", "…lowercase"),
              ("names/place_ordinary", "Places made of ordinary words, typed"), ("names/place_ordinary|lower", "…lowercase"),
              ("family:ids", "Identifiers with check digits (41 kinds)"), ("family:obfuscated", "Obfuscated digits and e-mails"),
              ("family:code", "Credentials in code and config (24 kinds)"), ("family:tool", "Tool output: JSON, CSV, logs, shell, SQL"),
              ("family:agent", "Agent traffic: CSV with headers, config files, user names in paths")]
    rows = []
    for key, title in groups:
        row = [title]
        n = 0
        for t in tools:
            g = (t["metrics"].get(ds) or {}).get("by_adversarial_group", {}).get(key)
            row.append("–" if not g else "%s (%d/%d)" % (pct(g["leak_rate_pct"]), g["leaked"], g["spans"]))
        rows.append(row)
    return table(["Group"] + [t["name"] for t in tools], rows)


def main():
    summary = load("summary.json", {"tools": []})
    tools = sort_tools(summary["tools"])
    not_run = [t for t in summary["tools"] if not t.get("metrics")]
    sel = load("model_select.json", {})
    lat = load("latency.json")
    use = load("usefulness.json")
    cons = load("consistency_heldout.json")
    notes_path = os.path.join(RES, "notes.md")
    notes = open(notes_path, encoding="utf-8").read() if os.path.exists(notes_path) else ""
    main_ids = ["extratunnel_strict", "extratunnel_smart", "extratunnel_prototype"]
    out = []
    w = out.append

    w("# Benchmark results\n")
    w("Public-dataset runs from 24 November 2026; ExtraTunnel Cloud, the regex baseline, Presidio with its default large spaCy model "
      "and the industry scenario set added 15 December 2026. One laptop (Apple M2, 16 GB). Everything here was produced by the scripts in this folder; "
      "the commands are at the end. All data is synthetic: either public synthetic PII datasets or documents generated by "
      "`bench/adversarial.py`. No real customer text was used. These are internal tests, not an independent audit.\n")
    w("Read the section **Where ExtraTunnel loses** before quoting any number from this page.\n")
    dec_path = os.path.join(RES, "december.md")
    if os.path.exists(dec_path):
        w(open(dec_path, encoding="utf-8").read().strip() + "\n")
        w("## November 2026: the app engine\n")
    intro = notes.split("<!-- losses -->")
    if intro and intro[0].strip():
        w(intro[0].strip() + "\n")

    w("## What was measured\n")
    w("A tool reads a document and hides the parts it thinks are private. The datasets say which parts really are private "
      "(the gold spans). Three numbers come out of that:\n")
    w("- **Leak rate.** A gold span counts as leaked unless every letter and digit in it was hidden. Lower is better. "
      "\"Direct identifiers\" are names, organisations, places, addresses, e-mail, phone, government and financial numbers, "
      "other IDs, credentials, network addresses and user names. Dates, times, amounts and descriptive attributes "
      "(occupation, gender, religion and the like) are reported in the per-category tables and in \"all labels\".\n"
      "- **Leak rate, form words excluded.** The same, but a span does not count as leaked when the only thing left "
      "readable is a company-form word (Inc, Ltd, Corporation …), an honorific (Mr, Dr …), \"the/of/and\" or a single "
      "letter. ExtraTunnel leaves those readable on purpose; this column shows how much of its leak rate that explains. "
      "It is applied to every tool the same way.\n"
      "- **Over-masking.** The share of tokens outside every gold span that the tool hid. Lower means the AI can read more "
      "of the harmless text. The datasets do not label everything that is private, so this overstates over-masking a "
      "little for every tool.\n")
    w("**Splits.** `dev` documents come from each dataset's train split (and the adversarial dev generator) and were read "
      "while the engine was built. `heldout` documents come from each dataset's test or validation split (and a second "
      "adversarial generator with different names, sentence frames and seed). Every table below is held-out "
      "unless it says otherwise, and the numbers are from the final engine. Held-out leaks were not read to tune the "
      "engine; two changes were made after the first held-out scoring and both are described under Caveats.\n")

    w("## Tools\n")
    rows = [[t["name"], t.get("kind") or "", t.get("version") or "", "run", t.get("notes") or ""] for t in tools]
    rows += [[t["name"], t.get("kind") or "", t.get("version") or "", "**not run**", t.get("notes") or ""] for t in not_run]
    w(table(["Tool", "Kind", "Version", "Status", "Notes"], rows) + "\n")

    if any("heldout_sample" in t["metrics"] for t in tools):
        w("## Same documents for every tool: the held-out sample\n")
        w("`bench/data/heldout_sample.jsonl` is a fixed cross-section of the held-out sets (150 documents from each of the "
          "three public English sets and 265 from the adversarial suite). Slow tools and tools run elsewhere are scored on "
          "it, and every other tool's score on exactly those documents is shown beside them.\n")
        w(overview(tools, "heldout_sample") + "\n")
        w("Leak rate by category on the sample (number of gold spans in brackets):\n")
        w(by_category(tools, "heldout_sample") + "\n")

    for ds in ("adversarial", "gretel_finance", "nemotron_pii", "ai4privacy_500k", "gretel_finance_multilingual", "ai4privacy_500k_multilingual"):
        present = [t for t in tools if ds in t["metrics"] and t["metrics"][ds].get("coverage") == "full"]
        if not present:
            continue
        w("## %s\n" % DATASET_TITLES[ds])
        m0 = present[0]["metrics"][ds]
        w("%d documents, %s characters, %d gold spans (%d direct identifiers). Tools that covered only the sample are in the table above.\n"
          % (m0["docs"], format(m0["chars"], ","), m0["all"]["spans"], m0["direct_identifiers"]["spans"]))
        w(overview(present, ds) + "\n")
        w("Leak rate by category:\n")
        w(by_category(present, ds) + "\n")
        if ds == "adversarial":
            w("By kind of document (leaked / gold spans):\n")
            w(adversarial_groups(present) + "\n")

    # PRD targets
    strict = next((t for t in tools if t.get("id") == "extratunnel_strict"), None)
    if strict and "adversarial" in strict["metrics"]:
        g = strict["metrics"]["adversarial"].get("by_adversarial_group", {})
        w("## Against the PRD targets\n")
        rows = []
        for key, title, target in (("family:names", "Names missed, as typed (people, companies, places; ordinary and uncommon)", "under 2%"),
                                   ("family:names|lower", "Names missed, lowercase", "under 5%"),
                                   ("family:names|upper", "Names missed, capitals", "no target set")):
            if key in g:
                v = g[key]
                people = [g.get(k) for k in ("names/person_ordinary" + key[len("family:names"):], "names/person_unusual" + key[len("family:names"):])]
                pl = sum(p["leaked"] for p in people if p)
                pn = sum(p["spans"] for p in people if p)
                met = "" if target == "no target set" else (" — **met**" if v["leak_rate_pct"] < float(target.split()[1].rstrip("%")) else " — **not met**")
                rows.append([title, target, "%s (%d of %d)%s" % (pct(v["leak_rate_pct"]), v["leaked"], v["spans"], met),
                             "%s (%d of %d)" % (pct(100.0 * pl / pn) if pn else "–", pl, pn)])
        w(table(["Measure (held-out adversarial names, strict mode)", "PRD target", "All names", "People only"], rows) + "\n")
        if lat:
            c = lat["cases"]
            rows = []
            for key, label in (("prompt_2000_words|strict|off", "name model off"), ("prompt_2000_words|strict|fast", "fast tier"),
                               ("prompt_2000_words|strict|auto", "auto (what ships)"), ("prompt_2000_words|strict|accurate", "accurate tier")):
                if key in c:
                    rows.append(["Sealing a 2,000-word prompt, strict, " + label, "under 300 ms (p95)", "%d ms best, %d ms median of %d runs [%s]"
                                 % (c[key]["best_ms"], c[key]["median_ms"], c[key]["runs"], c[key]["detector"])])
            mem = lat.get("memory", {})
            if mem:
                rows.append(["Peak memory with the name model loaded", "under 700 MB",
                             "; ".join("%s: %s MB" % (k, v) for k, v in mem.items())])
            w(table(["Measure", "PRD target", "Measured"], rows) + "\n")
            w("Machine load average while timing: %s at the start, %s at the end (8 cores; other builds were running on the "
              "machine all day, so treat the times as upper bounds).\n" % (lat["machine"].get("load_average_at_start"), lat["machine"].get("load_average_at_end")))

    if lat:
        w("## Speed and memory\n")
        rows = []
        for key, r in lat["cases"].items():
            name, mode, det = key.split("|")
            rows.append([name.replace("_", " "), mode, det, format(r["chars"], ","), r["best_ms"], r["median_ms"], r["detector_ms"],
                         r["detector"], "%.2f" % (r["best_ms"] / 1000.0 / r["chars"] * 100000), r["checker_ms"]])
        w(table(["Input", "Mode", "Name model", "Characters", "Best ms", "Median ms", "Of which model ms", "Model status",
                 "Seconds per 100 KB (best)", "Checker ms"], rows) + "\n")
    rows = []
    for t in tools:
        ms = [(ds, m.get("ms_per_1k_chars")) for ds, m in t["metrics"].items() if m.get("ms_per_1k_chars")]
        if not ms and not t.get("peak_rss_mb"):
            continue
        g = dict(ms)
        rows.append([t["name"], g.get("gretel_finance", "–"), g.get("nemotron_pii", "–"), g.get("adversarial", "–"),
                     t.get("peak_rss_mb") or "–", t.get("install_mb") or "–"])
    if rows:
        w("Per-tool figures from the benchmark runs themselves (one process per tool, documents sealed one at a time, "
          "milliseconds per 1,000 characters after warm-up). The benchmark runs shared the machine with other jobs; use "
          "them to compare tools with each other, not as absolute speeds.\n")
        w(table(["Tool", "Gretel (long documents)", "Nemotron", "Adversarial (short documents)", "Peak memory MB", "Install size MB"], rows) + "\n")

    if sel:
        w("## Choosing the name model (dev split only)\n")
        w("Candidates had to be usable commercially, run through onnxruntime without PyTorch, and fit the memory target. "
          "Each was run alone on the dev adversarial names (typed, lowercase, capitals) and on person names in a dev sample "
          "of Nemotron-PII. `bench/model_select.py` reproduces this.\n")
        rows = []
        for name, r in sel.items():
            rows.append([name, r["licence"], r["onnx_mb"], pct(r["adversarial_dev_missed_person_typed"]), pct(r["adversarial_dev_missed_person_lower"]),
                         pct(r["adversarial_dev_missed_all_typed"]), pct(r["adversarial_dev_missed_all_lower"]),
                         r["nemotron_dev_person_missed_typed"], r["nemotron_dev_person_missed_lower"],
                         pct(r["adversarial_dev_other_words_flagged_pct"]), r["warm_ms_2000_words"], r["rss_mb_after_load_and_run"]])
        w(table(["Candidate", "Licence", "File MB", "People missed, typed", "People missed, lowercase", "All names missed, typed",
                 "All names missed, lowercase", "Nemotron people missed, typed", "…lowercase", "Other words flagged",
                 "ms for 2,000 words", "Memory MB"], rows) + "\n")

    if use:
        w("## Does the AI stay useful?\n")
        w("%d tasks (e-mail drafting, summarising, arithmetic on hidden amounts, date maths, ranking, table questions, "
          "extraction), one run each per arm, model `%s` through the local `claude` command; %d model calls in total. "
          "A run is correct only if every programmatic check on the final text passes. The tasks were written by us.\n"
          % (use["tasks"], use["model"], use["calls"]))
        kinds = sorted({k for s in use["summary"].values() for k in s["by_kind"]})
        titles = {"plain": "No masking (everything leaves)", "extratunnel_strict": "ExtraTunnel strict, full round trip",
                  "extratunnel_smart": "ExtraTunnel smart, full round trip",
                  "mask_only": "Conventional mask → model → unmask, ExtraTunnel's detection, no compute tags",
                  "gliner_mask": "Conventional mask → model → unmask, GLiNER PII detection"}
        rows = []
        for arm in ("plain", "extratunnel_strict", "extratunnel_smart", "mask_only", "gliner_mask"):
            s = use["summary"].get(arm)
            if not s:
                continue
            rows.append([titles[arm], "%d / %d" % (s["correct"], s["runs"]), s["errors"],
                         "–" if arm == "plain" else "%d / %d" % (s["runs_with_private_text_outbound"], s["runs"])]
                        + ["%d/%d" % tuple(s["by_kind"].get(k, [0, 0])) for k in kinds])
        w(table(["Arm", "Correct", "Call errors", "Runs where a private string left the machine"] + kinds, rows) + "\n")
        fails = [r for r in use["records"] if not r.get("ok")]
        if fails:
            w("Failed runs:\n")
            w(table(["Arm", "Task", "What failed"], [[r["arm"], r["task"], (r["error"] or ", ".join(r["failed"]))[:120]] for r in fails]) + "\n")

    if cons:
        w("## Sealer against the independent checker\n")
        w("Every held-out document was sealed (name model off, so the rules alone are tested) and the output given to "
          "`certify.violations`. A blocked document means the two pieces of code disagree: either the sealer let something "
          "through or the checker is stricter than the sealer.\n")
        w(table(["Mode / dataset", "Documents", "Blocked by the checker"],
                [[k, v["documents"], v["blocked_by_checker"]] for k, v in cons.items()]) + "\n")

    if len(intro) > 1:
        w(intro[1].strip() + "\n")
    with open(os.path.join(HERE, "RESULTS.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(out))
    print("wrote bench/RESULTS.md (%d tools with numbers, %d not run)" % (len(tools), len(not_run)))


if __name__ == "__main__":
    main()
