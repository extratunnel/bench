#!/bin/bash
# SPDX-License-Identifier: AGPL-3.0-only
# SPDX-FileCopyrightText: 2026 ExtraTunnel (Someet Shende, Shivansh Dwivedi)
# Install ONE competitor tool into bench/.venv, run it, and (optionally) remove it again.
#   bash bench/setup_competitors.sh presidio|spacy|scrubadub|llm_guard [--keep]
# It refuses to start when free disk space is under the floor, because the test machine ran out of disk.
set -euo pipefail
cd "$(dirname "$0")/.."
TOOL="${1:?tool name}"; KEEP="${2:-}"
FLOOR_MB="${FLOOR_MB:-1500}"
free_mb() { df -m ~ | tail -1 | awk '{print $4}'; }
if [ "$(free_mb)" -lt "$FLOOR_MB" ]; then echo "only $(free_mb) MB free (floor $FLOOR_MB MB): not installing $TOOL"; exit 3; fi
export UV_CACHE_DIR="$PWD/bench/.cache/uv" HF_HOME="$PWD/bench/.cache/hf"
[ -d bench/.venv ] || uv venv --python 3.12 bench/.venv
PY=bench/.venv/bin/python
case "$TOOL" in
  presidio)  uv pip install --python $PY presidio-analyzer "spacy>=3.7"
             MODEL="${PRESIDIO_SPACY_MODEL:-en_core_web_lg}"; $PY -m spacy download "$MODEL"; RUNNER=presidio ;;
  spacy)     uv pip install --python $PY "spacy>=3.7"; $PY -m spacy download en_core_web_sm; RUNNER=spacy_ner ;;
  scrubadub) uv pip install --python $PY scrubadub; RUNNER=scrubadub_tool ;;
  llm_guard) uv pip install --python $PY llm-guard; RUNNER=llm_guard ;;
  *) echo "unknown tool"; exit 2 ;;
esac
du -sm bench/.venv | awk '{print "installed size (MB):", $1}'
$PY bench/run_tool.py --tool "$RUNNER" --split heldout
python3 bench/score.py && python3 bench/report.py
if [ "$KEEP" != "--keep" ]; then rm -rf bench/.venv bench/.cache/uv bench/.cache/hf; echo "removed bench/.venv and caches"; fi
