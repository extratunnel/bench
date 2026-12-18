# Changelog

All notable changes to the benchmark: data, scoring rules, tools and published results. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/). Releases are named by month (`2026.12`), because a release is a set of results.

## [Unreleased]

- First public release, as its own repository: the harness, the data with a licence table, every tool's predictions, and a CI check that the recorded scores rebuild from them.

## [2026.12] - 2026-12-15

### Added
- ExtraTunnel Cloud's detector in its smart and strict modes, run from its TypeScript source.
- The industry scenario set: 360 documents from nine kinds of company, with every private value labelled.
- Microsoft Presidio with its large spaCy model, and a plain regex baseline.
- The full Cloud pipeline: latency, values reaching the model, and exact restore.
- Scoring of tools run elsewhere from a predictions file (`score_external.py`), used for Amazon Comprehend.

## 2026.11 - 2026-11-24

### Added
- The harness, the leak and over-masking rules, and the shared 715-document held-out sample.
- Samples of the Gretel finance, NVIDIA Nemotron-PII and Ai4Privacy datasets, and the adversarial set with valid check digits.
- The desktop app engine in its modes, spaCy NER, scrubadub, GLiNER PII and two BERT NER models.
- Latency, consistency, name-model selection and the usefulness test.

[Unreleased]: https://github.com/extratunnel/bench/compare/v2026.12...HEAD
[2026.12]: https://github.com/extratunnel/bench/releases/tag/v2026.12
