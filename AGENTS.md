# AGENTS.md

Instructions for AI coding agents (and a quick orientation for people). This is the ExtraTunnel PII benchmark: a Python harness, synthetic labelled data, every tool's raw predictions and the reports built from them. Its value is that the numbers can be trusted, so keep changes small, reproducible and honest.

## Commands

Python 3.10 or later; the check and the scorer use the standard library only.

| What | Command |
| --- | --- |
| The quick check | `python3 bench/check.py` |
| Rebuild the scores from the stored predictions | `python3 bench/score.py` (held-out) or `python3 bench/score.py --split dev` |
| Rebuild the report | `python3 bench/report.py` |
| Run one tool | `python3 bench/run_tool.py --tool <runner>` (see `bench/runners/`) |
| Install, run and remove one comparison tool | `bash bench/setup_competitors.sh presidio\|spacy\|scrubadub\|llm_guard` |
| Score a tool run elsewhere | `python3 bench/score_external.py --tool "Name" --pred preds.jsonl` |
| Leaked spans, for tuning | `python3 bench/leaks.py` (dev split only) |
| Secret scan | `gitleaks dir --config .gitleaks.toml .` |

## Layout

| Path | What |
| --- | --- |
| `bench/data/` | The data, JSON lines; licences in `bench/data/LICENSES.md` |
| `bench/harness.py` | Loading, the scoring rules and the label groups |
| `bench/runners/` | One file per tool, with `setup()` and `mask(text)` |
| `bench/results/preds/<tool>/` | Each tool's predictions (offsets and labels) and `meta.json` |
| `bench/results/summary.json`, `bench/RESULTS.md` | Generated: don't edit by hand. Hand-written notes go in `bench/results/notes.md` |
| `bench/adversarial.py`, `bench/idgen.py`, `bench/industry.py` | Generators for ExtraTunnel's own sets (fixed seeds) |

## Rules for the data and the numbers

- **Never tune on a `heldout` file.** Read `dev` files and the industry set to build or fix a detector; held-out files are only scored. `leaks.py` enforces this; don't work around it.
- Don't change a scoring rule and a tool in the same pull request. A change to `harness.py` reruns `score.py` and `report.py`, and the pull request says how the numbers moved.
- Data is synthetic: fictional people ("Alex"), `example.com` addresses, published test numbers, identifiers generated with valid check digits by `idgen.py`. Don't add real text, scraped text or anything from a customer.
- A new public dataset needs a licence that allows redistribution; add it to `bench/data/LICENSES.md` and `NOTICE`.
- No model weights, virtual environments or caches in the repository (`.venv/`, `.cache/`, `*.onnx`).
- Each tool's `meta.json` records its version and settings. A result without them isn't added.

## Claims and wording

- Report what was measured, on which set and which date; say when ExtraTunnel loses.
- Don't write "never", "guarantee", "100%" (except as a measured number), "fully private" or similar absolutes.
- Say **readiness**, not compliance.
- These are tests by the team that makes ExtraTunnel, not an independent audit; keep that sentence where numbers are quoted.

## Pull requests

One change per pull request, `python3 bench/check.py` passing, and the checklist in the pull request template. A maintainer reviews every change (see `.github/CODEOWNERS`). Contributors sign the CLA once.
