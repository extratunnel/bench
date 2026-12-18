#!/usr/bin/env bash
# SPDX-License-Identifier: AGPL-3.0-only
# SPDX-FileCopyrightText: 2026 ExtraTunnel (Someet Shende, Shivansh Dwivedi)
# Reruns everything added in December 2026 (ExtraTunnel Cloud, regex baseline, Presidio large, industry set) and rebuilds RESULTS.md.
# Needs Node 22.18+, uv, ~1.5 GB free disk. From the repo root: bash bench/run_december.sh
set -euo pipefail
cd "$(dirname "$0")/.."
[ -d bench/.venv ] || uv venv -q --python 3.12 bench/.venv
PY=bench/.venv/bin/python
uv pip install -q --python $PY presidio-analyzer "spacy>=3.7" scrubadub onnxruntime tokenizers numpy pip
for m in en_core_web_lg en_core_web_sm; do $PY -c "import $m" 2>/dev/null || $PY -m spacy download $m -q; done
G=bench/.cache/models/knowledgator/gliner-pii-edge-v1.0; mkdir -p $G/onnx
for f in tokenizer.json onnx/model_quint8.onnx; do [ -f $G/$f ] || curl -sL -o $G/$f "https://huggingface.co/knowledgator/gliner-pii-edge-v1.0/resolve/main/$f"; done
python3 bench/industry.py
python3 bench/run_tool.py --tool extratunnel_cloud
python3 bench/run_tool.py --tool extratunnel_cloud_strict
python3 bench/run_tool.py --tool regex_baseline
python3 bench/run_tool.py --tool extratunnel_strict --datasets industry
python3 bench/run_tool.py --tool extratunnel_smart --datasets industry
PRESIDIO_SPACY_MODEL=en_core_web_lg $PY bench/run_tool.py --tool presidio
$PY bench/run_tool.py --tool spacy_ner --datasets industry
$PY bench/run_tool.py --tool scrubadub_tool --datasets industry
$PY bench/run_tool.py --tool gliner_pii_edge --datasets industry
NODE_NO_WARNINGS=1 node bench/cloud_roundtrip.ts
ET_MODE=strict NODE_NO_WARNINGS=1 node bench/cloud_roundtrip.ts
python3 bench/score.py
python3 bench/industry_report.py
python3 bench/cloud_report.py
python3 bench/report.py
