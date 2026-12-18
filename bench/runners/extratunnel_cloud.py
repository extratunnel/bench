# SPDX-License-Identifier: AGPL-3.0-only
# SPDX-FileCopyrightText: 2026 ExtraTunnel (Someet Shende, Shivansh Dwivedi)
"""ExtraTunnel Cloud detector (cloud/src/detect, the engine behind the console and the gateway), default policy
minimum confidence 0.6. Runs the TypeScript source unchanged in a Node 22 subprocess."""
import json
import os
import subprocess

NAME = "ExtraTunnel Cloud"
KIND = "privacy gateway (this project)"
VERSION = "cloud/src/detect (working tree, Dec 2026), min confidence 0.6"
NOTES = "The detector shipped in ExtraTunnel Cloud: patterns with checksum validators, secret scanners, medical terms and name lists. No ML model."
HERE = os.path.dirname(os.path.abspath(__file__))
_state = {}


def setup():
    _state["p"] = subprocess.Popen(["node", os.path.join(HERE, "_cloud_detect.mjs")], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                   text=True, encoding="utf-8", bufsize=1, env=dict(os.environ, NODE_NO_WARNINGS="1"))


def mask(text):
    p = _state["p"]
    p.stdin.write(json.dumps({"text": text}) + "\n")
    p.stdin.flush()
    r = json.loads(p.stdout.readline())
    _state["last_ms"] = r["ms"]
    return [tuple(s) for s in r["spans"]]


def install_mb():
    root = os.path.join(HERE, "..", "..", "cloud", "src")
    return round(sum(os.path.getsize(os.path.join(b, f)) for b, _, fs in os.walk(root) for f in fs) / 1e6, 1)
