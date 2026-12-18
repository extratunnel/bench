# SPDX-License-Identifier: AGPL-3.0-only
# SPDX-FileCopyrightText: 2026 ExtraTunnel (Someet Shende, Shivansh Dwivedi)
"""Choose the on-device name model by measurement.

Runs each candidate (quantized ONNX, onnxruntime CPU, no torch) on
  * the DEV split of the adversarial names family (typed / lowercase / capitals)
  * person-name spans in a DEV sample of Nemotron-PII (typed and lowercased)
and reports: missed name spans, share of non-name words flagged, warm latency
for a 2,000-word prompt, resident memory after loading.

    app/.venv/bin/python bench/model_select.py [candidate ...]

Results go to bench/results/model_select.json. The held-out split is not read here.
"""
from __future__ import annotations

import ast
import json
import os
import re
import resource
import subprocess
import sys
import time

import numpy as np
import onnxruntime as ort
from tokenizers import Tokenizer

HERE = os.path.dirname(os.path.abspath(__file__))
MODELS = os.path.join(HERE, ".cache", "models")

CANDIDATES = {
    "bert-base-NER-uncased": dict(kind="tokcls", dir="Xenova/bert-base-NER-uncased", onnx="onnx/model_quantized.onnx",
                                  keep=("PER", "ORG", "LOC"), licence="MIT (dslim/bert-base-NER-uncased)", lower=False),
    "bert-small-pii": dict(kind="tokcls", dir="gravitee-io/bert-small-pii-detection", onnx="model.quant.onnx",
                           keep=("PERSON", "ORGANIZATION", "LOCATION"), licence="Apache-2.0", lower=False),
    "ai4privacy-modernbert": dict(kind="tokcls", dir="ai4privacy/llama-ai4privacy-english-anonymiser-openpii",
                                  onnx="onnx/model_quantized.onnx", keep=("PRIVATE",), licence="MIT", lower=False),
    "gliner-pii-edge": dict(kind="gliner", dir="knowledgator/gliner-pii-edge-v1.0", onnx="onnx/model_quint8.onnx",
                            licence="Apache-2.0"),
    "gliner-pii-small": dict(kind="gliner", dir="knowledgator/gliner-pii-small-v1.0", onnx="onnx/model_quint8.onnx",
                             licence="Apache-2.0"),
}
GLINER_LABELS = ["name", "organization", "location city", "location address"]


def session(path, threads=4):
    so = ort.SessionOptions()
    so.intra_op_num_threads = threads
    so.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
    return ort.InferenceSession(path, so, providers=["CPUExecutionProvider"])


class TokCls:
    def __init__(self, spec, window=192, stride=160):
        d = os.path.join(MODELS, spec["dir"])
        self.tok = Tokenizer.from_file(os.path.join(d, "tokenizer.json"))
        self.tok.no_truncation()
        self.tok.no_padding()
        cfg = json.load(open(os.path.join(d, "config.json")))
        self.labels = [cfg["id2label"][str(i)] for i in range(len(cfg["id2label"]))]
        self.keep = spec["keep"]
        self.sess = session(os.path.join(d, spec["onnx"]))
        self.inputs = [i.name for i in self.sess.get_inputs()]
        self.window, self.stride = window, stride
        enc = self.tok.encode("a")
        self.cls, self.sep = enc.ids[0], enc.ids[-1]

    def spans(self, text):
        enc = self.tok.encode(text, add_special_tokens=False)
        ids, offs = enc.ids, enc.offsets
        if not ids:
            return []
        flagged = np.zeros(len(ids), dtype=bool)
        windows = []
        start = 0
        while True:
            windows.append((start, min(len(ids), start + self.window)))
            if start + self.window >= len(ids):
                break
            start += self.stride
        for b in range(0, len(windows), 8):
            batch = windows[b:b + 8]
            width = max(e - s for s, e in batch) + 2
            arr = np.zeros((len(batch), width), dtype=np.int64)
            mask = np.zeros_like(arr)
            for i, (s, e) in enumerate(batch):
                row = [self.cls] + ids[s:e] + [self.sep]
                arr[i, :len(row)] = row
                mask[i, :len(row)] = 1
            feed = {"input_ids": arr, "attention_mask": mask}
            if "token_type_ids" in self.inputs:
                feed["token_type_ids"] = np.zeros_like(arr)
            logits = self.sess.run(None, feed)[0]
            pred = logits.argmax(-1)
            for i, (s, e) in enumerate(batch):
                for j in range(e - s):
                    lab = self.labels[pred[i, j + 1]]
                    if lab != "O" and lab.split("-")[-1] in self.keep:
                        flagged[s + j] = True
        out = []
        for i, f in enumerate(flagged):
            if f:
                a, b = offs[i]
                if out and a <= out[-1][1] + 1:
                    out[-1][1] = max(out[-1][1], b)
                else:
                    out.append([a, b])
        return [(a, b) for a, b in out]


class Gliner:
    """Token-level GLiNER through ONNX, without the gliner package."""
    WORD = re.compile(r"\w+(?:[-_]\w+)*|\S")

    def __init__(self, spec, labels=GLINER_LABELS, threshold=0.3, max_words=220):
        d = os.path.join(MODELS, spec["dir"])
        self.tok = Tokenizer.from_file(os.path.join(d, "tokenizer.json"))
        self.tok.no_truncation()
        self.tok.no_padding()
        self.sess = session(os.path.join(d, spec["onnx"]))
        self.labels, self.threshold, self.max_words = labels, threshold, max_words
        self.prompt = []
        for lab in labels:
            self.prompt += ["<<ENT>>", lab]
        self.prompt.append("<<SEP>>")

    def _run(self, words):
        seq = self.prompt + [w for w, _, _ in words]
        enc = self.tok.encode(seq, is_pretokenized=True)
        wm = np.zeros(len(enc.ids), dtype=np.int64)
        prev = None
        for i, wid in enumerate(enc.word_ids):
            if wid is not None and wid != prev and wid >= len(self.prompt):
                wm[i] = wid - len(self.prompt) + 1
            prev = wid
        feed = {"input_ids": np.array([enc.ids], dtype=np.int64),
                "attention_mask": np.ones((1, len(enc.ids)), dtype=np.int64),
                "words_mask": wm[None, :], "text_lengths": np.array([[len(words)]], dtype=np.int64)}
        out = self.sess.run(None, feed)[0]
        return out

    def spans(self, text):
        words = [(m.group(), m.start(), m.end()) for m in self.WORD.finditer(text)]
        found = []
        for base in range(0, len(words), self.max_words):
            chunk = words[base:base + self.max_words]
            if not chunk:
                continue
            out = self._run(chunk)
            out = np.squeeze(out)
            L, C = len(chunk), len(self.labels)
            # arrange to (3, L, C)
            shape = out.shape
            if shape == (3, L, C):
                pass
            elif shape == (L, C, 3):
                out = out.transpose(2, 0, 1)
            elif shape == (3, C, L):
                out = out.transpose(0, 2, 1)
            else:
                raise RuntimeError("unexpected GLiNER output shape %s for L=%d C=%d" % (shape, L, C))
            prob = 1 / (1 + np.exp(-out))
            st, en, ins = prob
            for c in range(C):
                starts = np.where(st[:, c] > self.threshold)[0]
                ends = np.where(en[:, c] > self.threshold)[0]
                for s in starts:
                    for e in ends:
                        if e < s or e - s > 12:
                            continue
                        if (ins[s:e + 1, c] > self.threshold).all():
                            found.append((float(ins[s:e + 1, c].mean()), chunk[s][1], chunk[e][2]))
        found.sort(reverse=True)
        chosen = []
        for score, a, b in found:
            if all(b <= x or a >= y for x, y in chosen):
                chosen.append((a, b))
        return sorted(chosen)


def load(name):
    spec = CANDIDATES[name]
    return TokCls(spec) if spec["kind"] == "tokcls" else Gliner(spec)


ALNUM = re.compile(r"\w")
WORD = re.compile(r"\w+")


def covered(span, masks, text):
    a, b = span
    for i in range(a, b):
        if ALNUM.match(text[i]) and not any(x <= i < y for x, y in masks):
            return False
    return True


def name_docs():
    docs = []
    with open(os.path.join(HERE, "data", "adversarial_dev.jsonl"), encoding="utf-8") as fh:
        for line in fh:
            d = json.loads(line)
            if d["family"] == "names":
                docs.append(d)
    return docs


def nemotron_docs(limit=250):
    docs = []
    path = os.path.join(HERE, "data", "raw", "nemotron_train.jsonl")
    if not os.path.exists(path):
        return docs
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            r = json.loads(line)
            spans = [s for s in ast.literal_eval(r["spans"]) if s["label"] in ("first_name", "last_name", "name")]
            if spans and len(r["text"]) < 2500:
                docs.append({"text": r["text"], "spans": spans})
            if len(docs) >= limit:
                break
    return docs


def rss_mb():
    out = subprocess.run(["ps", "-o", "rss=", "-p", str(os.getpid())], capture_output=True, text=True).stdout
    return int(out.strip() or 0) / 1024.0


def evaluate(name):
    base = rss_mb()
    t0 = time.time()
    model = load(name)
    load_s = time.time() - t0
    res = {"candidate": name, "licence": CANDIDATES[name]["licence"], "load_seconds": round(load_s, 2),
           "onnx_mb": round(os.path.getsize(os.path.join(MODELS, CANDIDATES[name]["dir"], CANDIDATES[name]["onnx"])) / 1e6, 1)}
    stats = {}
    fp_words = all_words = 0
    for d in name_docs():
        masks = model.spans(d["text"])
        for s in d["spans"]:
            key = (s["label"], d["style"])
            hit = covered((s["start"], s["end"]), masks, d["text"])
            st = stats.setdefault(key, [0, 0])
            st[0] += 0 if hit else 1
            st[1] += 1
        if d["style"] == "typed":
            for m in WORD.finditer(d["text"]):
                if not any(m.start() < s["end"] and s["start"] < m.end() for s in d["spans"]):
                    all_words += 1
                    fp_words += any(m.start() < y and x < m.end() for x, y in masks)
    res["adversarial_dev_missed"] = {"%s|%s" % k: "%.1f%% (%d/%d)" % (100.0 * v[0] / v[1], v[0], v[1])
                                     for k, v in sorted(stats.items())}
    for style in ("typed", "lower", "upper"):
        miss = sum(v[0] for k, v in stats.items() if k[1] == style)
        tot = sum(v[1] for k, v in stats.items() if k[1] == style)
        res["adversarial_dev_missed_all_%s" % style] = round(100.0 * miss / tot, 2)
        miss = sum(v[0] for k, v in stats.items() if k[1] == style and k[0].startswith("person"))
        tot = sum(v[1] for k, v in stats.items() if k[1] == style and k[0].startswith("person"))
        res["adversarial_dev_missed_person_%s" % style] = round(100.0 * miss / tot, 2)
    res["adversarial_dev_other_words_flagged_pct"] = round(100.0 * fp_words / max(1, all_words), 2)

    for style, fn in (("typed", lambda s: s), ("lower", str.lower)):
        miss = tot = 0
        for d in nemotron_docs():
            text = fn(d["text"])
            if len(text) != len(d["text"]):
                continue
            masks = model.spans(text)
            for s in d["spans"]:
                tot += 1
                miss += 0 if covered((s["start"], s["end"]), masks, text) else 1
        res["nemotron_dev_person_missed_%s" % style] = "%.1f%% (%d/%d)" % (100.0 * miss / max(1, tot), miss, tot)

    words = []
    for d in nemotron_docs(60):
        words += d["text"].split()
    prompt = " ".join(words[:2000])
    model.spans(prompt)
    times = []
    for _ in range(3):
        t0 = time.time()
        model.spans(prompt)
        times.append(time.time() - t0)
    res["warm_ms_2000_words"] = round(1000 * min(times))
    res["rss_mb_after_load_and_run"] = round(rss_mb())
    res["rss_mb_before_load"] = round(base)
    return res


def main():
    names = sys.argv[1:] or list(CANDIDATES)
    out_path = os.path.join(HERE, "results", "model_select.json")
    results = {}
    if os.path.exists(out_path):
        results = json.load(open(out_path))
    for name in names:
        if len(names) > 1:      # one process per candidate so memory numbers are clean
            proc = subprocess.run([sys.executable, os.path.abspath(__file__), name], capture_output=True, text=True)
            sys.stdout.write(proc.stdout)
            sys.stderr.write(proc.stderr[-2000:])
            continue
        res = evaluate(name)
        if os.path.exists(out_path):
            results = json.load(open(out_path))
        results[name] = res
        os.makedirs(os.path.dirname(out_path), exist_ok=True)
        json.dump(results, open(out_path, "w"), indent=1)
        print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
