# bench

Benchmarks for ExtraTunnel Cloud (`src/detect` in [extratunnel/cloud](https://github.com/extratunnel/cloud), December 2026) and the app engine (`app/extratunnel/engine/` in [extratunnel/desktop](https://github.com/extratunnel/desktop), November 2026). The ExtraTunnel runners look for them at `app/` and `cloud/` next to this folder; see the repository README. Results: [RESULTS.md](RESULTS.md) (people) and `results/summary.json` (machines).

| File | What it does |
| --- | --- |
| `fetch_data.py` | Downloads small samples of three public synthetic PII datasets to `data/raw/` (not kept in git) |
| `adversarial.py`, `idgen.py` | Generates the adversarial suite: `data/adversarial_dev.jsonl` and `data/adversarial_heldout.jsonl`. `idgen.py` makes identifiers with valid check digits, independently of the engine's validators |
| `prepare.py` | Turns everything into one schema and writes `data/<set>_<split>.jsonl` and `data/heldout_sample.jsonl` |
| `run_tool.py`, `runners/` | Runs one tool over the data and saves what it masked to `results/preds/<tool>/` |
| `score.py`, `harness.py` | Scores every tool that has predictions; writes `results/summary.json` |
| `score_external.py` | Scores a tool that was run elsewhere from a predictions file and adds it to the summary and the report |
| `leaks.py` | Lists leaked spans for the dev split (refuses the held-out split) |
| `consistency.py` | Seals every document and checks the result with the independent checker |
| `model_select.py` | The comparison of candidate name models (dev split) |
| `latency.py` | Speed and memory of sealing |
| `usefulness.py` | 30 tasks through a live model, with and without masking |
| `industry.py` | Writes the industry scenario set `data/industry_heldout.jsonl` (hotel, hospital, bank KYC, payments, support, code, agent tool calls, insurance, global SaaS) |
| `runners/extratunnel_cloud.py`, `runners/_cloud_detect.mjs` | Runs the Cloud detector's TypeScript source unchanged in Node |
| `runners/regex_baseline.py` | A plain regex baseline |
| `industry_report.py` | Precision, recall, F1 and leak per industry -> `results/industry.json` |
| `cloud_roundtrip.ts` | Full Cloud seal path: latency p50/p95/p99, values reaching the model, exact restore -> `results/cloud_pipeline.json` |
| `cloud_report.py` | Writes the December section `results/december.md` |
| `run_december.sh` | One command for everything added in December: `bash bench/run_december.sh` |
| `report.py` | Builds `RESULTS.md` from the files in `results/` and the hand-written `results/notes.md` |
| `setup_competitors.sh` | Installs one competitor into `bench/.venv`, runs it, and removes it again |

Splits: `dev` was read while the engine was built; `heldout` was only scored. Never tune on `heldout`.
