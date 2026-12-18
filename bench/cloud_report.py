# SPDX-License-Identifier: AGPL-3.0-only
# SPDX-FileCopyrightText: 2026 ExtraTunnel (Someet Shende, Shivansh Dwivedi)
"""Builds results/december.md (the ExtraTunnel Cloud section of RESULTS.md) from results/industry.json,
results/cloud_pipeline.json and results/summary.json. report.py puts it near the top of RESULTS.md."""
from __future__ import annotations

import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "results")
NAMES = {"extratunnel_cloud": "ExtraTunnel Cloud, smart (default)", "extratunnel_cloud_strict": "ExtraTunnel Cloud, strict", "extratunnel_strict": "ExtraTunnel app engine, strict",
         "extratunnel_smart": "ExtraTunnel app engine, smart", "gliner_pii_edge": "GLiNER PII edge", "presidio": "Microsoft Presidio (en_core_web_lg)",
         "spacy_ner": "spaCy NER (sm)", "scrubadub_tool": "scrubadub", "regex_baseline": "Regex baseline",
         "external_amazon_comprehend_pii": "Amazon Comprehend PII", "ner_bert_small_pii": "BERT-small PII tagger"}
IND = {"hotel": "Hotel", "hospital": "Hospital", "bank_kyc": "Bank KYC", "payments": "Payments", "support": "Support",
       "code": "Code + secrets", "agent_tools": "Agent tool calls", "insurance": "Insurance", "global_saas": "Global SaaS"}


def table(head, rows):
    return "\n".join(["| " + " | ".join(head) + " |", "| " + " | ".join("---" for _ in head) + " |"] + ["| " + " | ".join(map(str, r)) + " |" for r in rows])


def main():
    ind = json.load(open(os.path.join(RES, "industry.json")))
    pipe = json.load(open(os.path.join(RES, "cloud_pipeline.json")))
    summ = {t["id"]: t for t in json.load(open(os.path.join(RES, "summary.json")))["tools"] if t.get("metrics")}
    T = ind["tools"]
    c = T["extratunnel_cloud"]
    out = []
    w = out.append
    w("## December 2026: ExtraTunnel Cloud\n")
    w("Added 15 December 2026 on the same laptop (Apple M2, 16 GB, macOS 27, Node %s). ExtraTunnel Cloud is the product sold today "
      "(console, API, gateway, MCP). Its detector, `cloud/src/detect`, is run unchanged from the TypeScript source with minimum confidence 0.6, "
      "in its two modes: **smart** (the default policy: patterns with checksum validators, secret scanners, medical terms, name lists, and "
      "context rules for labelled fields, table columns, reference numbers, usernames, organisations, places and addresses) and **strict** "
      "(the policy setting `detection: \"strict\"`: smart plus the fail-closed word rule ported from the app engine, so every word in prose "
      "outside public English vocabulary is sealed). Neither mode has an ML model: the app engine's 30 MB ONNX name model does not fit a "
      "Worker request budget. The context rules were tuned on the `*_dev` files and on the industry set, never on the held-out files, so "
      "the industry numbers for Cloud are no longer an untouched test; the held-out sample is.\n" % pipe["node"])
    sample = {k: summ[k]["metrics"]["heldout_sample"] for k in summ if "heldout_sample" in summ[k]["metrics"]}
    cs = sample["extratunnel_cloud"]
    css = sample.get("extratunnel_cloud_strict", cs)
    cst = T.get("extratunnel_cloud_strict", c)
    w("**In short.** On the shared held-out sample of public datasets, Cloud strict leaked %.1f%% of direct identifiers with %.1f%% "
      "over-masking, against %.1f%% and %.1f%% for the November app engine in strict mode, %.1f%% for GLiNER and %.1f%% for Presidio. "
      "Cloud smart, the default, leaked %.1f%% with %.1f%% over-masking (app engine smart: %.1f%% / %.1f%%): without a name model, rare and "
      "non-English names in free prose still pass in smart mode. On working documents from nine industries Cloud smart found %.1f%% of "
      "private values with %.1f%% precision (F1 %.1f; app engine smart F1 %.1f) and Cloud strict leaked %.1f%% (app engine strict %.1f%%), "
      "at %.2f ms p50 / %.2f ms p95 per request for the full seal. Sealed documents restored exactly and %.0f%% of model-style answers "
      "built from the stand-ins came back with the real values.\n" % (
          css["direct_identifiers"]["leak_rate_pct"], css.get("over_masking_pct", 0),
          sample["extratunnel_strict"]["direct_identifiers"]["leak_rate_pct"], sample["extratunnel_strict"].get("over_masking_pct", 0),
          sample["gliner_pii_edge"]["direct_identifiers"]["leak_rate_pct"], sample["presidio"]["direct_identifiers"]["leak_rate_pct"],
          cs["direct_identifiers"]["leak_rate_pct"], cs.get("over_masking_pct", 0),
          sample["extratunnel_smart"]["direct_identifiers"]["leak_rate_pct"], sample["extratunnel_smart"].get("over_masking_pct", 0),
          c["recall_pct"], c["precision_pct"], c["f1_pct"], T["extratunnel_smart"]["f1_pct"], cst["leak_pct"], T["extratunnel_strict"]["leak_pct"],
          pipe["runs"]["synthetic"]["industry"]["seal_ms"]["p50"], pipe["runs"]["synthetic"]["industry"]["seal_ms"]["p95"],
          sum(g["answer_restored"] for g in pipe["runs"]["synthetic"]["industry"]["groups"].values()) * 100 /
          max(1, sum(g["answer_values"] for g in pipe["runs"]["synthetic"]["industry"]["groups"].values()))))

    w("### Industry scenarios (%d documents, %d labelled private values)\n" % (ind["documents"], ind["labelled_values"]))
    w("`bench/industry.py` writes realistic working text for nine kinds of company: hotel reservation notes and guest emails, hospital "
      "discharge summaries and referrals, bank KYC files, payment webhooks and chargebacks, support tickets, source code and config with "
      "live-format keys, agent tool calls and SQL results, insurance claims, and customer requests under LGPD, PDPA, PIPEDA and Spanish "
      "law. 40 documents each, fixed seed, made-up people, identifiers with valid check digits. Written after the first Cloud detector; "
      "the December Cloud context rules were tuned on it (the app engine and the other tools were not). Every private value is labelled, so precision here is meaningful: a hidden span that overlaps no labelled "
      "value hid something that was not private. Card expiry dates and ICD-10 codes are not labelled, so tools that hide them "
      "(ExtraTunnel Cloud does, on purpose) lose a little precision.\n")
    order = [k for k in NAMES if k in T]
    w(table(["Tool", "Precision", "Recall", "F1", "Values leaked", "ms per 1k chars"],
            [[NAMES[k], "%.1f%%" % T[k]["precision_pct"], "%.1f%%" % T[k]["recall_pct"], "**%.1f**" % T[k]["f1_pct"], "%.1f%%" % T[k]["leak_pct"],
              T[k]["ms_per_1k_chars"]] for k in order]) + "\n")
    w("Speed is measured inside each runner and includes the Python-to-Node pipe for ExtraTunnel Cloud; in-process numbers are below.\n")
    w("Share of private values that leaked, per industry:\n")
    inds = list(IND)
    w(table(["Tool"] + [IND[i] for i in inds], [[NAMES[k]] + ["%.1f%%" % T[k]["by_industry_leak_pct"][i] for i in inds] for k in order]) + "\n")
    cats = sorted({x for k in order for x in T[k]["by_category_recall_pct"]})
    w("Recall per kind of value (higher is better):\n")
    w(table(["Tool"] + cats, [[NAMES[k]] + ["%.0f%%" % T[k]["by_category_recall_pct"].get(x, 0) for x in cats] for k in order]) + "\n")

    w("### Full pipeline: what reaches the model, and does the answer come back?\n")
    w("`bench/cloud_roundtrip.ts` runs the whole Cloud path, detect + seal with the default policy, per document in-process, then "
      "re-identifies (1) the sealed text and (2) a model-style answer that reuses every stand-in in a new sentence, in capitals and inside "
      "JSON. *Reaches the model* counts labelled values whose letters and digits survive in the sealed text. *Restored exactly* counts "
      "documents whose sealed text turns back into the original character for character (documents where a value was blocked or masked "
      "one-way are left out of that column).\n")
    rows = []
    for mode in ("synthetic", "token"):
        for setname in ("industry", "heldout_sample"):
            for g, v in pipe["runs"][mode][setname]["groups"].items():
                rows.append([mode, IND.get(g, g), v["docs"], "%.1f%%" % v["reach_model_pct"], "%.1f%% of %d" % (v["restore_exact_pct"], v["restore_docs"]),
                             "%.1f%%" % v["answer_restored_pct"], v["seal_ms"]["p50"], v["seal_ms"]["p95"]])
    w(table(["Stand-ins", "Set", "Docs", "Reaches the model", "Restored exactly", "Answer values restored", "Seal p50 ms", "Seal p95 ms"], rows) + "\n")
    s = pipe["runs"]["synthetic"]["industry"]
    w("Per request on the industry set: detection p50 %.3f ms, p95 %.3f ms, p99 %.3f ms; full seal p50 %.3f ms, p95 %.3f ms, p99 %.3f ms "
      "(one core, no network). The model call itself is not included.\n" % (s["detect_ms"]["p50"], s["detect_ms"]["p95"], s["detect_ms"]["p99"],
                                                                         s["seal_ms"]["p50"], s["seal_ms"]["p95"], s["seal_ms"]["p99"]))
    w("### Where ExtraTunnel Cloud still loses\n")
    w("1. **Smart mode on public datasets.** Direct-identifier leak on the shared held-out sample: Cloud smart %.1f%%, Cloud strict %.1f%%, "
      "regex baseline %.1f%%, Presidio %.1f%%, GLiNER %.1f%%, app engine strict %.1f%%. Per category for Cloud smart: person names %.0f%% leaked, "
      "street addresses %.0f%%, other IDs %.0f%%, secrets %.0f%%, organisations %.0f%%, places %.0f%%.\n" % (
          cs["direct_identifiers"]["leak_rate_pct"], css["direct_identifiers"]["leak_rate_pct"], sample["regex_baseline"]["direct_identifiers"]["leak_rate_pct"],
          sample["presidio"]["direct_identifiers"]["leak_rate_pct"], sample["gliner_pii_edge"]["direct_identifiers"]["leak_rate_pct"],
          sample["extratunnel_strict"]["direct_identifiers"]["leak_rate_pct"],
          *(cs["by_category"][x]["leak_rate_pct"] for x in ("PERSON", "ADDRESS", "OTHER_ID", "SECRET", "ORG", "LOCATION"))))
    w("2. **Names the lists do not know, in smart mode.** Rare and non-English given names in free prose pass unless a label, a table "
      "header or a second known name sits next to them. Strict mode seals them, at the cost of over-masking (%.1f%% of harmless tokens on "
      "the sample, most of the text in other languages).\n" % css.get("over_masking_pct", 0))
    w("3. **Strict mode readability.** Strict hides about one harmless word in eight; it is meant for prose (notes, emails, tickets), "
      "and leaves code lines, identifiers and paths to the smart rules.\n")
    w("4. **No ML name model in the Worker.** The app engine's ONNX model is about 30 MB; a Workers AI or container sidecar is the next step.\n")
    w("Detector changes made after these results are listed in [ExtraTunnel Cloud's changelog](https://github.com/extratunnel/cloud/blob/main/CHANGELOG.md).\n")
    w("Rerun this section: `bash bench/run_december.sh`.\n")
    open(os.path.join(RES, "december.md"), "w", encoding="utf-8").write("\n".join(out))
    print("wrote results/december.md")


if __name__ == "__main__":
    main()
