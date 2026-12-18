<!-- readme:hero -->
<div align="center">

<!-- art:start -->
<p align="center">
<a href="https://extratunnel.ai/?utm_source=github&utm_medium=readme&utm_campaign=bench"><picture><source media="(prefers-color-scheme: dark)" srcset=".github/readme/dark/hero.svg"><img alt="ExtraTunnel bench: How much private data gets through? Same documents for every tool, scored the same way. Including where we lose." src=".github/readme/light/hero.svg" width="100%"></picture></a>
</p>
<!-- art:end -->

**How much private data gets past a PII detector, and how much harmless text it hides: the harness, the held-out data and the raw predictions behind ExtraTunnel's detection numbers, so you can check them or run your own tool.**

<!-- art:start -->
<p align="center">
<a href="https://extratunnel.ai/benchmarks?utm_source=github&utm_medium=readme&utm_campaign=bench"><picture><source media="(prefers-color-scheme: dark)" srcset=".github/readme/dark/btn-results.svg"><img alt="See the results" src=".github/readme/light/btn-results.svg" height="44"></picture></a>
<a href="#build-from-source"><picture><source media="(prefers-color-scheme: dark)" srcset=".github/readme/dark/btn-run.svg"><img alt="Run it yourself" src=".github/readme/light/btn-run.svg" height="44"></picture></a>
<a href="https://extratunnel.ai/get-demo?utm_source=github&utm_medium=readme&utm_campaign=bench"><picture><source media="(prefers-color-scheme: dark)" srcset=".github/readme/dark/btn-backtest.svg"><img alt="Back-test your files" src=".github/readme/light/btn-backtest.svg" height="44"></picture></a>
</p>
<!-- art:end -->

[![License: AGPL-3.0](https://img.shields.io/badge/license-AGPL--3.0-0c0c0d.svg)](LICENSE)
[![CI](https://github.com/extratunnel/bench/actions/workflows/ci.yml/badge.svg)](https://github.com/extratunnel/bench/actions/workflows/ci.yml)
[![Latest release](https://img.shields.io/github/v/release/extratunnel/bench?include_prereleases&label=release&color=ff5a1f)](https://github.com/extratunnel/bench/releases)
[![Data: CC BY 4.0 and Apache-2.0](https://img.shields.io/badge/data-CC%20BY%204.0%20%C2%B7%20Apache--2.0-0c0c0d.svg)](bench/data/LICENSES.md)

[Results](bench/RESULTS.md) · [Run the check](#build-from-source) · [Reproduce](#reproduce) · [Score your tool](#score-your-own-tool) · [How it works](#how-it-works) · [Contributing](CONTRIBUTING.md)

</div>

<!-- readme:h:what-it-does -->
<!-- art:start -->
<picture><source media="(prefers-color-scheme: dark)" srcset=".github/readme/dark/h-what-it-does.svg"><img alt="What it does: One harness, nine tools, the same documents." src=".github/readme/light/h-what-it-does.svg" width="100%"></picture>

<picture><source media="(prefers-color-scheme: dark)" srcset=".github/readme/dark/stats.svg"><img alt="715 held-out documents. 450 public, 265 hard cases we wrote. Not tuned on.; 2,430 direct identifiers. Names, emails, phones, IDs, credentials, addresses.; 9.8% leaked, Cloud strict. Public documents. Lowest of the tools we ran.; 37.9% leaked, Cloud smart. Public documents. Our weak spot: rare or non-English first names. Source: RESULTS.md. Internal test, not an independent audit." src=".github/readme/light/stats.svg" width="100%"></picture>
<!-- art:end -->
<a id="what-it-does"></a><!-- art:heading ## What it does -->

| | |
| --- | --- |
| **Leak rate** | The share of labelled private values (names, emails, ids, keys, addresses…) that a tool left readable. A value counts as leaked if any letter or digit of it is left unmasked |
| **Over-masking** | The share of harmless words a tool hid anyway: the cost of a strict setting |
| **Data** | 8,670 synthetic documents: samples of three public PII datasets (Gretel, NVIDIA Nemotron, Ai4Privacy), an adversarial set with identifiers that pass their check digits, and 360 working documents from nine industries |
| **Held out** | Every set has a `dev` split, which was read while detectors were tuned, and a `heldout` split, which was only scored. A 715-document held-out sample is shared by every tool, so all of them are compared on the same text |
| **Tools compared** | ExtraTunnel Cloud and the desktop app engine (each in its modes), Microsoft Presidio, spaCy NER, scrubadub, GLiNER PII, two BERT NER models, Amazon Comprehend (scored from its saved output) and a plain regex baseline |
| **Also measured** | Speed and memory, exact restore after sealing, and usefulness: 30 tasks through a live model with and without masking |

The full results, with the tables per dataset, per kind of value and per industry: [bench/RESULTS.md](bench/RESULTS.md). Read its section **Where ExtraTunnel loses** before quoting a number.

<!-- readme:h:install -->
<!-- art:start -->
<picture><source media="(prefers-color-scheme: dark)" srcset=".github/readme/dark/h-install.svg"><img alt="Install: Get the data and the harness." src=".github/readme/light/h-install.svg" width="100%"></picture>
<!-- art:end -->
<a id="install"></a><!-- art:heading ## Install -->

Nothing to install for the check and the scores: Python 3.10 or later and this repository. To try the product the numbers come from, the ExtraTunnel apps are at [extratunnel.ai/download](https://extratunnel.ai/download?utm_source=github&utm_medium=readme&utm_campaign=bench).

<!-- readme:cta -->
<!-- art:start -->
<p>
<a href="https://extratunnel.ai/contact-sales?utm_source=github&utm_medium=readme&utm_campaign=bench"><picture><source media="(prefers-color-scheme: dark)" srcset=".github/readme/dark/btn-talk.svg"><img alt="Talk to us" src=".github/readme/light/btn-talk.svg" height="44"></picture></a>
<a href="https://extratunnel.ai/get-demo?utm_source=github&utm_medium=readme&utm_campaign=bench"><picture><source media="(prefers-color-scheme: dark)" srcset=".github/readme/dark/btn-backtest.svg"><img alt="Back-test your files" src=".github/readme/light/btn-backtest.svg" height="44"></picture></a>
</p>
<!-- art:end -->

<!-- readme:h:build-from-source -->
<!-- art:start -->
<picture><source media="(prefers-color-scheme: dark)" srcset=".github/readme/dark/h-build-from-source.svg"><img alt="Build from source: Read it, build it, run it." src=".github/readme/light/h-build-from-source.svg" width="100%"></picture>
<!-- art:end -->
<a id="build-from-source"></a><!-- art:heading ## Build from source -->

```sh
git clone https://github.com/extratunnel/bench.git
cd bench
python3 bench/check.py     # a few seconds, standard library only, no network
python3 bench/score.py     # rebuilds bench/results/summary.json from the stored predictions
python3 bench/report.py    # rebuilds bench/RESULTS.md
```

`check.py` checks that every data file parses, ids are unique and every labelled span lies inside its text, then reruns the regex baseline on the held-out sample and confirms it scores exactly what `results/summary.json` records.

<!-- readme:h:reproduce -->
## Reproduce

Every number in [bench/RESULTS.md](bench/RESULTS.md) comes from files in this repository, and CI checks that they still rebuild.

**1. The scores, from the stored predictions (no installs, no network).** `bench/results/preds/<tool>/` holds what each tool masked on each held-out file (offsets and labels, no text) and a `meta.json` with its version and settings.

```sh
python3 bench/score.py && python3 bench/report.py
git diff --stat bench/results/summary.json bench/RESULTS.md     # empty: the recorded results reproduce
```

**2. A tool's predictions, by running it again.** Open-source tools install into `bench/.venv` and are removed afterwards:

```sh
bash bench/setup_competitors.sh presidio     # or spacy, scrubadub, llm_guard
python3 bench/run_tool.py --tool regex_baseline
```

The ExtraTunnel runners read the engines from sibling checkouts:

```sh
git clone https://github.com/extratunnel/desktop.git ../desktop && ln -s ../desktop/app app
git clone https://github.com/extratunnel/cloud.git ../cloud && ln -s ../cloud cloud
python3 bench/run_tool.py --tool extratunnel_cloud           # Node 22.18 or later
python3 bench/run_tool.py --tool extratunnel_strict          # the desktop engine; see its README for the name models
python3 bench/score.py && python3 bench/report.py
```

`bash bench/run_december.sh` reruns everything added in December 2026 (about 1.5 GB of tools and models). Timings depend on the machine; the recorded ones are from an Apple M2 with 16 GB.

**3. Amazon Comprehend.** It is a paid API, so it was run outside this repository and scored from its output. The predictions are stored in `bench/results/preds/external_amazon_comprehend_pii/` (one file per held-out set) and `bench/results/preds/amazon_comprehend_heldout_sample.jsonl` (the sample in one file), and step 1 rescores them. To produce them again with your own AWS account (about $0.40 at the time):

- Call `DetectPiiEntities` in `us-east-1` with `LanguageCode` `en` on the 715 documents of `bench/data/heldout_sample.jsonl`. The recorded run joined the documents into 7 requests of up to 60 KB, separated by blank lines, and mapped the offsets back to each document; sending one document per request is simpler and can differ slightly at document edges.
- Write one line per document, `{"id": "<id>", "spans": [{"start": <BeginOffset>, "end": <EndOffset>, "label": "<Type>", "score": <Score>}]}`, including documents with no entities.
- Score it:

```sh
python3 bench/score_external.py --tool "Amazon Comprehend PII" --pred comprehend.jsonl \
  --kind "commercial API" --version "DetectPiiEntities, us-east-1, <date>"
```

### Score your own tool

Write one JSON line per document of `bench/data/heldout_sample.jsonl`: `{"id": "...", "spans": [{"start": 0, "end": 5, "label": "NAME"}]}`, character offsets into `text`, end exclusive. Then:

```sh
python3 bench/score_external.py --tool "My tool 1.0" --pred my_tool.jsonl --version 1.0
```

It is scored with the same rules, added to `summary.json` and shown in the held-out sample table of `RESULTS.md`. Pull requests with results for other tools are welcome; include the version and settings.

<!-- readme:h:how-it-works -->
<!-- art:start -->
<picture><source media="(prefers-color-scheme: dark)" srcset=".github/readme/dark/h-how-it-works.svg"><img alt="How it works: Same documents, same scoring, every tool." src=".github/readme/light/h-how-it-works.svg" width="100%"></picture>
<!-- art:end -->
<a id="how-it-works"></a><!-- art:heading ## How it works -->

```
 fetch_data.py ─► data/raw/ ─► prepare.py ─┐
 adversarial.py, idgen.py ─────────────────┼─► data/<set>_{dev,heldout}.jsonl, data/heldout_sample.jsonl
 industry.py ──────────────────────────────┘                     │
                                                                 ▼
 runners/<tool>.py ◄── run_tool.py ──► results/preds/<tool>/<set>.jsonl   (offsets and labels only)
                                                                 │
                         score.py, harness.py ◄──────────────────┘
                                 │
                                 ▼
          results/summary.json ─► report.py (+ results/notes.md) ─► RESULTS.md
```

- `harness.py` holds the scoring rules: a labelled span leaks if any letter or digit in it is left unmasked; over-masking counts hidden tokens that overlap no label. "Direct identifiers" are names, usernames, organisations, places, addresses, emails, phones, government, financial and other ids, secrets, network and crypto addresses.
- Each runner in `runners/` wraps one tool behind the same small interface (`setup()`, then `mask(text)` per document) and records its version and settings in `meta.json`.
- `leaks.py` lists leaked spans for the `dev` split only and refuses the held-out split, so a detector can't be tuned on the test.

More in [docs/architecture.md](docs/architecture.md).

<!-- readme:h:what-leaves-your-device -->
<!-- art:start -->
<picture><source media="(prefers-color-scheme: dark)" srcset=".github/readme/dark/h-what-leaves-your-device.svg"><img alt="What leaves your device: Short, specific, and written down." src=".github/readme/light/h-what-leaves-your-device.svg" width="100%"></picture>
<!-- art:end -->
<a id="what-leaves-your-device"></a><!-- art:heading ## What leaves your device -->

The check and the scorer make no network calls. Other scripts do, only when you run them:

| What | Where to | When |
| --- | --- | --- |
| A request for rows of the three public datasets | `datasets-server.huggingface.co` | `bench/fetch_data.py` |
| Package and model downloads | PyPI, Hugging Face, spaCy's model releases | `setup_competitors.sh`, `run_december.sh` |
| The 30 synthetic task documents, plain and masked | Anthropic, through the `claude` command-line tool you are signed in to | `bench/usefulness.py` only |
| Synthetic documents | Amazon Comprehend, with your AWS credentials | Only if you run that comparison yourself; the stored results came from a run elsewhere |

No real personal data is in this repository: everything is synthetic. Details: [docs/privacy.md](docs/privacy.md).

<!-- readme:h:status-and-roadmap -->
<!-- art:start -->
<picture><source media="(prefers-color-scheme: dark)" srcset=".github/readme/dark/h-status-and-roadmap.svg"><img alt="Status and roadmap: What works today, and what is next." src=".github/readme/light/h-status-and-roadmap.svg" width="100%"></picture>
<!-- art:end -->
<a id="status-and-roadmap"></a><!-- art:heading ## Status and roadmap -->

- **Public datasets and the app engine:** run on 24 November 2026. **ExtraTunnel Cloud, the regex baseline, Presidio with its large spaCy model and the industry set:** 15 December 2026. One laptop (Apple M2, 16 GB).
- **Limits:** these are tests by the team that makes ExtraTunnel, not an independent audit. The industry set was written by the same team, and the Cloud detector's context rules were tuned on it, so for Cloud it is no longer an untouched test; the held-out sample is. LLM Guard was not run (its install did not fit the test machine).
- **Coming:** more tools (LLM Guard, cloud PII services), more non-English text, and a rerun with each release of the ExtraTunnel engines.

See [CHANGELOG.md](CHANGELOG.md).

<!-- readme:h:what-are-we-selling -->
<!-- art:start -->
<picture><source media="(prefers-color-scheme: dark)" srcset=".github/readme/dark/h-what-are-we-selling.svg"><img alt="What are we selling?: Free apps. Paid help for companies." src=".github/readme/light/h-what-are-we-selling.svg" width="100%"></picture>
<!-- art:end -->
<a id="what-are-we-selling"></a><!-- art:heading ## What are we selling? -->

ExtraTunnel is **open core**, and we'd rather say so plainly:

- **Free:** this benchmark, the desktop app and gateway, the browser extension, the Android app and the Cloud's code, under the AGPL-3.0, and our data sets under CC BY 4.0.
- **Paid:** the hosted [ExtraTunnel Cloud](https://extratunnel.ai/pricing?utm_source=github&utm_medium=readme&utm_campaign=bench) for teams, and a [commercial licence](COMMERCIAL-LICENSE.md) for companies that want to embed ExtraTunnel in a closed product or can't accept the AGPL.

We publish the harness, the data and every tool's raw predictions so the numbers can be checked, including the ones where ExtraTunnel loses.

<!-- readme:h:extratunnel-repositories -->
<!-- art:start -->
<picture><source media="(prefers-color-scheme: dark)" srcset=".github/readme/dark/h-extratunnel-repositories.svg"><img alt="ExtraTunnel repositories: Five repos, one idea." src=".github/readme/light/h-extratunnel-repositories.svg" width="100%"></picture>
<!-- art:end -->
<a id="extratunnel-repositories"></a><!-- art:heading ## ExtraTunnel repositories -->

| Repository | What it is |
| --- | --- |
| [shield-android](https://github.com/extratunnel/shield-android) | The Android app |
| [desktop](https://github.com/extratunnel/desktop) | The Mac and Windows app, with the on-device sealing engine (the "app engine" here) |
| [browser-extension](https://github.com/extratunnel/browser-extension) | Seals ChatGPT, Claude and Gemini in the browser |
| [cloud](https://github.com/extratunnel/cloud) | ExtraTunnel Cloud: the API and console on Cloudflare Workers, self-hostable |
| **[bench](https://github.com/extratunnel/bench)** | This repository |

<!-- readme:h:contributing -->
<!-- art:start -->
<picture><source media="(prefers-color-scheme: dark)" srcset=".github/readme/dark/h-contributing.svg"><img alt="Contributing: Help us catch more." src=".github/readme/light/h-contributing.svg" width="100%"></picture>
<!-- art:end -->
<a id="contributing"></a><!-- art:heading ## Contributing -->

Results for other tools, new adversarial cases, non-English documents and fixes to the scoring are welcome. Start with [CONTRIBUTING.md](CONTRIBUTING.md); AI coding agents read [AGENTS.md](AGENTS.md). Before your first pull request is merged you sign the [Contributor Licence Agreement](CLA.md) by replying to the CLA bot: you keep your copyright, and ExtraTunnel may offer your contribution under the AGPL-3.0 and under its commercial licence. Everyone follows the [Code of Conduct](CODE_OF_CONDUCT.md).

<!-- readme:h:security -->
<!-- art:start -->
<picture><source media="(prefers-color-scheme: dark)" srcset=".github/readme/dark/h-security.svg"><img alt="Security: Found a hole? Tell us privately." src=".github/readme/light/h-security.svg" width="100%"></picture>
<!-- art:end -->
<a id="security"></a><!-- art:heading ## Security -->

Found real personal data in a data file, or a security problem in a script? Please don't open a public issue. Report it privately through [GitHub](https://github.com/extratunnel/bench/security/advisories/new) or email **someet@extratunnel.ai**. We confirm within 3 working days. See [SECURITY.md](SECURITY.md).

<!-- readme:h:license -->
<!-- art:start -->
<picture><source media="(prefers-color-scheme: dark)" srcset=".github/readme/dark/h-license.svg"><img alt="License: AGPL-3.0, or a commercial licence." src=".github/readme/light/h-license.svg" width="100%"></picture>
<!-- art:end -->
<a id="license"></a><!-- art:heading ## License -->

- **Code:** [GNU Affero General Public License v3.0 only](LICENSE).
- **Commercial licence:** see [COMMERCIAL-LICENSE.md](COMMERCIAL-LICENSE.md) or email someet@extratunnel.ai.
- **Our data, results, docs and chart:** [CC BY 4.0](LICENSE-docs).
- **Data from public datasets** keeps its own licence (Apache-2.0 or CC BY 4.0): see [bench/data/LICENSES.md](bench/data/LICENSES.md) and [NOTICE](NOTICE).

<!-- readme:h:trademarks-and-forks -->
<!-- art:start -->
<picture><source media="(prefers-color-scheme: dark)" srcset=".github/readme/dark/h-trademarks-and-forks.svg"><img alt="Trademarks and forks: Fork the code, not the name." src=".github/readme/light/h-trademarks-and-forks.svg" width="100%"></picture>
<!-- art:end -->
<a id="trademarks-and-forks"></a><!-- art:heading ## Trademarks and forks -->

Forks are welcome. "ExtraTunnel" and the logo are trademarks and aren't covered by the licences above, so a fork you publish needs its own name, and results you publish from changed code or data should say what changed. [TRADEMARKS.md](TRADEMARKS.md) has the full policy. "Based on the ExtraTunnel PII benchmark" is fine.

<!-- readme:footer -->
<!-- art:start -->
<a href="https://extratunnel.ai/?utm_source=github&utm_medium=readme&utm_campaign=bench"><picture><source media="(prefers-color-scheme: dark)" srcset=".github/readme/dark/footer.svg"><img alt="ExtraTunnel. An open benchmark of PII sealing. extratunnel.ai" src=".github/readme/light/footer.svg" width="100%"></picture></a>
<!-- art:end -->
