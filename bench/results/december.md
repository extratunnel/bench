## December 2026: ExtraTunnel Cloud

Added 15 December 2026 on the same laptop (Apple M2, 16 GB, macOS 27, Node v22.23.2). ExtraTunnel Cloud is the product sold today (console, API, gateway, MCP). Its detector, `cloud/src/detect`, is run unchanged from the TypeScript source with minimum confidence 0.6, in its two modes: **smart** (the default policy: patterns with checksum validators, secret scanners, medical terms, name lists, and context rules for labelled fields, table columns, reference numbers, usernames, organisations, places and addresses) and **strict** (the policy setting `detection: "strict"`: smart plus the fail-closed word rule ported from the app engine, so every word in prose outside public English vocabulary is sealed). Neither mode has an ML model: the app engine's 30 MB ONNX name model does not fit a Worker request budget. The context rules were tuned on the `*_dev` files and on the industry set, never on the held-out files, so the industry numbers for Cloud are no longer an untouched test; the held-out sample is.

**In short.** On the shared held-out sample of public datasets, Cloud strict leaked 8.7% of direct identifiers with 12.7% over-masking, against 9.6% and 14.9% for the November app engine in strict mode, 12.9% for GLiNER and 34.6% for Presidio. Cloud smart, the default, leaked 33.7% with 1.9% over-masking (app engine smart: 23.8% / 3.5%): without a name model, rare and non-English names in free prose still pass in smart mode. On working documents from nine industries Cloud smart found 99.4% of private values with 94.9% precision (F1 97.1; app engine smart F1 90.9) and Cloud strict leaked 0.0% (app engine strict 0.8%), at 0.22 ms p50 / 0.54 ms p95 per request for the full seal. Sealed documents restored exactly and 100% of model-style answers built from the stand-ins came back with the real values.

### Industry scenarios (360 documents, 1445 labelled private values)

`bench/industry.py` writes realistic working text for nine kinds of company: hotel reservation notes and guest emails, hospital discharge summaries and referrals, bank KYC files, payment webhooks and chargebacks, support tickets, source code and config with live-format keys, agent tool calls and SQL results, insurance claims, and customer requests under LGPD, PDPA, PIPEDA and Spanish law. 40 documents each, fixed seed, made-up people, identifiers with valid check digits. Written after the first Cloud detector; the December Cloud context rules were tuned on it (the app engine and the other tools were not). Every private value is labelled, so precision here is meaningful: a hidden span that overlaps no labelled value hid something that was not private. Card expiry dates and ICD-10 codes are not labelled, so tools that hide them (ExtraTunnel Cloud does, on purpose) lose a little precision.

| Tool | Precision | Recall | F1 | Values leaked | ms per 1k chars |
| --- | --- | --- | --- | --- | --- |
| ExtraTunnel Cloud, smart (default) | 94.9% | 99.4% | **97.1** | 0.6% | 0.59 |
| ExtraTunnel Cloud, strict | 77.0% | 100.0% | **87.0** | 0.0% | 0.68 |
| ExtraTunnel app engine, strict | 75.6% | 99.2% | **85.8** | 0.8% | 3.14 |
| ExtraTunnel app engine, smart | 93.8% | 88.2% | **90.9** | 11.8% | 3.03 |
| GLiNER PII edge | 62.7% | 87.3% | **73.0** | 12.7% | 208.01 |
| Microsoft Presidio (en_core_web_lg) | 80.4% | 72.7% | **76.3** | 27.3% | 28.0 |
| spaCy NER (sm) | 67.3% | 44.5% | **53.6** | 55.5% | 17.6 |
| scrubadub | 100.0% | 19.8% | **33.0** | 80.2% | 0.7 |
| Regex baseline | 100.0% | 47.1% | **64.0** | 52.9% | 0.16 |

Speed is measured inside each runner and includes the Python-to-Node pipe for ExtraTunnel Cloud; in-process numbers are below.

Share of private values that leaked, per industry:

| Tool | Hotel | Hospital | Bank KYC | Payments | Support | Code + secrets | Agent tool calls | Insurance | Global SaaS |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ExtraTunnel Cloud, smart (default) | 1.2% | 1.9% | 0.0% | 0.0% | 2.0% | 0.0% | 0.0% | 0.0% | 0.0% |
| ExtraTunnel Cloud, strict | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% |
| ExtraTunnel app engine, strict | 1.2% | 1.0% | 1.4% | 0.0% | 2.0% | 0.0% | 0.7% | 0.0% | 0.0% |
| ExtraTunnel app engine, smart | 19.8% | 5.3% | 1.4% | 11.0% | 32.7% | 0.0% | 11.8% | 20.0% | 0.0% |
| GLiNER PII edge | 7.2% | 17.0% | 8.2% | 10.4% | 11.3% | 18.4% | 11.0% | 24.5% | 2.7% |
| Microsoft Presidio (en_core_web_lg) | 26.9% | 17.5% | 21.2% | 29.3% | 21.3% | 66.0% | 41.9% | 19.0% | 24.3% |
| spaCy NER (sm) | 64.7% | 34.5% | 42.8% | 70.7% | 75.3% | 89.3% | 76.5% | 31.0% | 42.3% |
| scrubadub | 67.7% | 85.4% | 83.7% | 86.0% | 66.7% | 77.7% | 59.6% | 100.0% | 84.7% |
| Regex baseline | 54.5% | 65.0% | 46.2% | 48.8% | 55.3% | 29.1% | 52.9% | 60.0% | 53.2% |

Recall per kind of value (higher is better):

| Tool | ADDRESS | DATE | EMAIL | FINANCIAL_ID | GOV_ID | NETWORK | ORG | OTHER_ID | PERSON | PHONE | SECRET | USERNAME |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ExtraTunnel Cloud, smart (default) | 95% | 100% | 100% | 100% | 100% | 100% | 100% | 100% | 99% | 100% | 100% | 100% |
| ExtraTunnel Cloud, strict | 100% | 100% | 100% | 100% | 100% | 100% | 100% | 100% | 100% | 100% | 100% | 100% |
| ExtraTunnel app engine, strict | 92% | 100% | 100% | 100% | 100% | 100% | 81% | 99% | 100% | 100% | 100% | 100% |
| ExtraTunnel app engine, smart | 66% | 100% | 100% | 100% | 100% | 100% | 81% | 30% | 100% | 100% | 100% | 0% |
| GLiNER PII edge | 99% | 88% | 68% | 88% | 92% | 94% | 88% | 66% | 98% | 94% | 86% | 100% |
| Microsoft Presidio (en_core_web_lg) | 0% | 100% | 100% | 84% | 70% | 100% | 62% | 50% | 88% | 75% | 13% | 0% |
| spaCy NER (sm) | 17% | 96% | 4% | 40% | 44% | 26% | 25% | 37% | 80% | 0% | 5% | 33% |
| scrubadub | 0% | 0% | 100% | 3% | 33% | 3% | 0% | 3% | 0% | 75% | 13% | 0% |
| Regex baseline | 0% | 100% | 100% | 88% | 62% | 100% | 0% | 8% | 0% | 100% | 78% | 0% |

### Full pipeline: what reaches the model, and does the answer come back?

`bench/cloud_roundtrip.ts` runs the whole Cloud path, detect + seal with the default policy, per document in-process, then re-identifies (1) the sealed text and (2) a model-style answer that reuses every stand-in in a new sentence, in capitals and inside JSON. *Reaches the model* counts labelled values whose letters and digits survive in the sealed text. *Restored exactly* counts documents whose sealed text turns back into the original character for character (documents where a value was blocked or masked one-way are left out of that column).

| Stand-ins | Set | Docs | Reaches the model | Restored exactly | Answer values restored | Seal p50 ms | Seal p95 ms |
| --- | --- | --- | --- | --- | --- | --- | --- |
| synthetic | Hotel | 40 | 0.0% | 100.0% of 40 | 100.0% | 0.2 | 0.444 |
| synthetic | Hospital | 40 | 0.5% | 100.0% of 40 | 100.0% | 0.26 | 0.577 |
| synthetic | Bank KYC | 40 | 0.0% | 100.0% of 40 | 100.0% | 0.257 | 0.487 |
| synthetic | Payments | 40 | 0.0% | 100.0% of 40 | 100.0% | 0.204 | 0.325 |
| synthetic | Support | 40 | 2.0% | 100.0% of 40 | 100.0% | 0.142 | 0.364 |
| synthetic | Code + secrets | 40 | 0.0% | 100.0% of 40 | 100.0% | 0.213 | 0.71 |
| synthetic | Agent tool calls | 40 | 0.0% | 100.0% of 40 | 100.0% | 0.183 | 0.464 |
| synthetic | Insurance | 40 | 0.0% | 100.0% of 40 | 100.0% | 0.25 | 1.588 |
| synthetic | Global SaaS | 40 | 0.0% | 100.0% of 40 | 100.0% | 0.294 | 0.833 |
| synthetic | gretel_finance | 150 | 51.0% | 100.0% of 150 | 98.3% | 0.532 | 0.958 |
| synthetic | nemotron_pii | 150 | 46.1% | 100.0% of 150 | 99.8% | 0.298 | 0.702 |
| synthetic | ai4privacy_500k | 150 | 71.5% | 100.0% of 150 | 100.0% | 0.048 | 0.107 |
| synthetic | adversarial | 265 | 28.4% | 100.0% of 265 | 99.8% | 0.044 | 0.279 |
| token | Hotel | 40 | 0.0% | 100.0% of 40 | 100.0% | 0.131 | 0.256 |
| token | Hospital | 40 | 0.5% | 100.0% of 40 | 100.0% | 0.164 | 0.235 |
| token | Bank KYC | 40 | 0.0% | 100.0% of 40 | 100.0% | 0.146 | 0.265 |
| token | Payments | 40 | 0.0% | 100.0% of 40 | 100.0% | 0.147 | 0.191 |
| token | Support | 40 | 2.0% | 100.0% of 40 | 100.0% | 0.098 | 0.188 |
| token | Code + secrets | 40 | 0.0% | 100.0% of 40 | 100.0% | 0.103 | 0.141 |
| token | Agent tool calls | 40 | 0.0% | 100.0% of 40 | 100.0% | 0.109 | 0.152 |
| token | Insurance | 40 | 0.0% | 100.0% of 40 | 100.0% | 0.137 | 0.168 |
| token | Global SaaS | 40 | 0.0% | 100.0% of 40 | 100.0% | 0.082 | 0.12 |
| token | gretel_finance | 150 | 51.0% | 100.0% of 150 | 98.3% | 0.45 | 0.637 |
| token | nemotron_pii | 150 | 46.3% | 100.0% of 150 | 99.8% | 0.254 | 0.539 |
| token | ai4privacy_500k | 150 | 71.5% | 100.0% of 150 | 100.0% | 0.039 | 0.081 |
| token | adversarial | 265 | 28.4% | 100.0% of 265 | 99.8% | 0.034 | 0.193 |

Per request on the industry set: detection p50 0.121 ms, p95 0.292 ms, p99 0.663 ms; full seal p50 0.220 ms, p95 0.540 ms, p99 1.292 ms (one core, no network). The model call itself is not included.

### Where ExtraTunnel Cloud still loses

1. **Smart mode on public datasets.** Direct-identifier leak on the shared held-out sample: Cloud smart 33.7%, Cloud strict 8.7%, regex baseline 75.3%, Presidio 34.6%, GLiNER 12.9%, app engine strict 9.6%. Per category for Cloud smart: person names 37% leaked, street addresses 42%, other IDs 21%, secrets 19%, organisations 49%, places 59%.

2. **Names the lists do not know, in smart mode.** Rare and non-English given names in free prose pass unless a label, a table header or a second known name sits next to them. Strict mode seals them, at the cost of over-masking (12.7% of harmless tokens on the sample, most of the text in other languages).

3. **Strict mode readability.** Strict hides about one harmless word in eight; it is meant for prose (notes, emails, tickets), and leaves code lines, identifiers and paths to the smart rules.

4. **No ML name model in the Worker.** The app engine's ONNX model is about 30 MB; a Workers AI or container sidecar is the next step.

Detector changes made after these results are listed in [ExtraTunnel Cloud's changelog](https://github.com/extratunnel/cloud/blob/main/CHANGELOG.md).

Rerun this section: `bash bench/run_december.sh`.
