# SPDX-License-Identifier: AGPL-3.0-only
# SPDX-FileCopyrightText: 2026 ExtraTunnel (Someet Shende, Shivansh Dwivedi)
"""ONNX runners for the models tried as name detectors and for a GLiNER PII model.
No torch: onnxruntime + tokenizers only (the product venv has both)."""
import json
import os
import re

import numpy as np
import onnxruntime as ort
from tokenizers import Tokenizer

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE = os.path.join(HERE, ".cache", "models")
HOME_MODELS = os.path.join(os.path.expanduser("~"), ".extratunnel", "models")


def session(path, threads=4):
    so = ort.SessionOptions()
    so.intra_op_num_threads = threads
    so.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
    return ort.InferenceSession(path, so, providers=["CPUExecutionProvider"])


class TokenClassifier:
    """A plain token-classification model: every token whose best label is not O is masked."""

    def __init__(self, directory, keep=None, window=192, stride=160):
        self.tok = Tokenizer.from_file(os.path.join(directory, "tokenizer.json"))
        self.tok.no_truncation()
        self.tok.no_padding()
        cfg = json.load(open(os.path.join(directory, "config.json")))
        self.labels = [cfg["id2label"][str(i)] for i in range(len(cfg["id2label"]))]
        self.keep = keep
        self.sess = session(os.path.join(directory, "model.onnx"))
        self.inputs = {i.name for i in self.sess.get_inputs()}
        self.window, self.stride = window, stride
        probe = self.tok.encode("a")
        self.cls, self.sep = probe.ids[0], probe.ids[-1]

    def mask(self, text):
        enc = self.tok.encode(text, add_special_tokens=False)
        ids, offs = enc.ids, enc.offsets
        if not ids:
            return []
        label = [None] * len(ids)
        start = 0
        while True:
            end = min(len(ids), start + self.window)
            row = [self.cls] + ids[start:end] + [self.sep]
            feed = {"input_ids": np.array([row], dtype=np.int64), "attention_mask": np.ones((1, len(row)), dtype=np.int64)}
            if "token_type_ids" in self.inputs:
                feed["token_type_ids"] = np.zeros((1, len(row)), dtype=np.int64)
            pred = self.sess.run(None, feed)[0][0].argmax(-1)
            for j in range(end - start):
                lab = self.labels[pred[j + 1]]
                if lab != "O" and (self.keep is None or lab.split("-")[-1] in self.keep):
                    label[start + j] = lab.split("-")[-1]
            if end >= len(ids):
                break
            start += self.stride
        out = []
        for i, lab in enumerate(label):
            if lab:
                a, b = offs[i]
                if out and a <= out[-1][1] + 1 and out[-1][2] == lab:
                    out[-1][1] = max(out[-1][1], b)
                else:
                    out.append([a, b, lab])
        return [tuple(x) for x in out]


class Gliner:
    """Token-level GLiNER (knowledgator gliner-pii) run from its ONNX export, without the gliner package:
    the prompt is [<<ENT>> label]* <<SEP>> words, the output is start / end / inside scores per word and label."""
    WORD = re.compile(r"\w+(?:[-_]\w+)*|\S")

    def __init__(self, directory, onnx, labels, threshold=0.3, max_words=180):
        self.tok = Tokenizer.from_file(os.path.join(directory, "tokenizer.json"))
        self.tok.no_truncation()
        self.tok.no_padding()
        self.sess = session(os.path.join(directory, onnx))
        self.labels, self.threshold, self.max_words = labels, threshold, max_words
        self.prompt = []
        for lab in labels:
            self.prompt += ["<<ENT>>", lab]
        self.prompt.append("<<SEP>>")

    def mask(self, text):
        words = [(m.group(), m.start(), m.end()) for m in self.WORD.finditer(text)]
        found = []
        for base in range(0, len(words), self.max_words):
            chunk = words[base:base + self.max_words]
            enc = self.tok.encode(self.prompt + [w for w, _, _ in chunk], is_pretokenized=True)
            wm = np.zeros(len(enc.ids), dtype=np.int64)
            prev = None
            for i, wid in enumerate(enc.word_ids):
                if wid is not None and wid != prev and wid >= len(self.prompt):
                    wm[i] = wid - len(self.prompt) + 1
                prev = wid
            out = self.sess.run(None, {"input_ids": np.array([enc.ids], dtype=np.int64),
                                       "attention_mask": np.ones((1, len(enc.ids)), dtype=np.int64),
                                       "words_mask": wm[None, :],
                                       "text_lengths": np.array([[len(chunk)]], dtype=np.int64)})[0]
            out = np.squeeze(out)
            L, C = len(chunk), len(self.labels)
            if out.shape == (L, C, 3):
                out = out.transpose(2, 0, 1)
            elif out.shape == (3, C, L):
                out = out.transpose(0, 2, 1)
            elif out.shape != (3, L, C):
                raise RuntimeError("unexpected GLiNER output shape %s for %d words, %d labels" % (out.shape, L, C))
            st, en, ins = 1 / (1 + np.exp(-out))
            for c in range(C):
                starts = np.where(st[:, c] > self.threshold)[0]
                ends = np.where(en[:, c] > self.threshold)[0]
                for s in starts:
                    for e in ends:
                        if s <= e <= s + 12 and (ins[s:e + 1, c] > self.threshold).all():
                            found.append((float(ins[s:e + 1, c].mean()), chunk[s][1], chunk[e][2], self.labels[c]))
        # For masking, everything any label fired on is hidden: take the union of all spans
        # (the label of the best-scoring span wins where they overlap).
        found.sort(key=lambda f: (f[1], -f[2]))
        merged = []
        for score, a, b, lab in found:
            if merged and a < merged[-1][1]:
                if b > merged[-1][1] or score > merged[-1][3]:
                    merged[-1] = [merged[-1][0], max(b, merged[-1][1]), lab if score > merged[-1][3] else merged[-1][2],
                                  max(score, merged[-1][3])]
            else:
                merged.append([a, b, lab, score])
        return [(a, b, lab) for a, b, lab, _ in merged]
