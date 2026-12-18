# How the benchmark works

## Data

`bench/fetch_data.py` reads fixed slices of three public synthetic PII datasets through the Hugging Face datasets server into `bench/data/raw/` (not kept). `bench/prepare.py` maps their labels to one label set and writes `bench/data/<set>_dev.jsonl` and `<set>_heldout.jsonl`, plus multilingual held-out files and the shared `heldout_sample.jsonl`. `bench/adversarial.py` (with identifiers from `bench/idgen.py`) and `bench/industry.py` write ExtraTunnel's own sets with fixed seeds.

Each document is `{"id", "dataset", "text", "spans": [{"start", "end", "label", "cat"}]}` with character offsets, end exclusive.

## Splits

- `dev`: read while detectors were built and tuned. `bench/leaks.py` lists leaked spans here.
- `heldout`: scored only. `leaks.py` refuses it.
- `heldout_sample.jsonl`: 715 held-out documents (265 adversarial, 150 from each public dataset) that every tool is scored on, so tools that couldn't run on everything are still compared on the same text.

## Scoring (`bench/harness.py`)

- **Leak:** a labelled span leaks if any letter or digit in it is left unmasked. Partial masking still counts as a leak. A variant leaves out spans where only company-form words ("Inc.", "GmbH") stayed readable.
- **Direct identifiers:** person, username, organisation, location, address, email, phone, government id, financial id, other id, secret, network and crypto address. The headline numbers use these.
- **Over-masking:** of the word tokens that overlap no label, the share a tool masked.
- **Precision, recall, F1** on the industry set, where every private value is labelled: a hidden span that overlaps no label hid something that wasn't private.

## Running tools

`bench/run_tool.py --tool <name>` imports `bench/runners/<name>.py`, calls `setup()` once and `mask(text)` per document, and writes `bench/results/preds/<name>/<set>_<split>.jsonl` (`{"id", "spans": [[start, end, label]], "ms"}`) and `meta.json` with the tool's version, settings, timing and memory. `bench/score.py` scores every tool with predictions into `bench/results/summary.json`; `bench/report.py` builds `bench/RESULTS.md` from it and the hand-written `bench/results/notes.md`.

The ExtraTunnel runners load the engines from `app/` (the desktop repository's `app/` folder) and `cloud/` (the Cloud repository) next to `bench/`; symlinks to sibling checkouts work.

## Other measurements

- `bench/latency.py`: sealing speed and memory.
- `bench/consistency.py`: seals every document and checks the result with an independent checker.
- `bench/cloud_roundtrip.ts`: the full Cloud seal path, what reaches a recording model, and exact restore.
- `bench/usefulness.py`: 30 tasks through a live model, plain and masked, to see what masking costs.
- `bench/model_select.py`: the comparison of candidate name models on the dev split.
