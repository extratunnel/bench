## In one paragraph

In strict mode ExtraTunnel leaked fewer direct identifiers than every other tool we ran, on every held-out set except the Gretel financial documents, where a GLiNER PII model and the BERT-small PII tagger did better, mostly because ExtraTunnel leaves company-form words such as "Inc." readable. It pays for that with more over-masking than any other tool: it hides about one harmless token in seven in English text and most of the text in other languages. Smart mode, built for code and agent traffic, is the opposite trade: it hides very little that is harmless and does well on code, tool output and identifiers, but on ordinary business prose it leaks about as much as Amazon Comprehend and more than the GLiNER model. The on-device name model closes the known hole: lowercase ordinary-word person names went from 93% leaked in the prototype to 5% (strict, held-out). In the usefulness test, ExtraTunnel's round trip with compute-at-home got 29 of 30 tasks right; the conventional mask-and-unmask round trip got 10 of 30 with the same detection, because a model cannot add up numbers it cannot see.

<!-- losses -->

## Where ExtraTunnel loses

Stated plainly, from the held-out tables above.

1. **Company names, by the strict definition.** ExtraTunnel leaves company-form words (Inc, Ltd, LLC, Corporation, GmbH …) and honorifics readable on purpose, and the datasets count those as part of the name. On the Gretel documents that makes its direct-identifier leak rate 23% in strict mode, against 11% for the GLiNER PII model and 16% for the BERT-small PII tagger on the sample. With those spans set aside ExtraTunnel is at 7% and GLiNER at 11%. On the sample, the organisation category alone: GLiNER 16%, Presidio 25%, ExtraTunnel strict 38%.
2. **Company names made of ordinary words, in lowercase or capitals.** "first choice", "summit", "open door" typed without capitals: 24% still pass in strict mode on the held-out adversarial names (10 of 41), 20% in capitals. The name model does not know them and no rule can.
3. **Lowercase person names are at the edge of the PRD target.** All held-out names in lowercase: 4.3% missed against a target of under 5%. People alone: 2.5% (4 of 159). It is met, but with no margin, on one synthetic suite.
4. **Places and countries.** ExtraTunnel keeps a short public list (India, USA, UK, EU …) readable, and two-letter state codes pass as ordinary tokens. Location leak rate on the sample: GLiNER 4%, ExtraTunnel strict 17%, Comprehend 16%.
5. **Dates and times.** Strict mode misses about a third of the date spans on the sample (relative dates such as "a few months ago", bare years, clock times, odd formats); the BERT-small PII tagger and Presidio do better on dates. Times of day are not sealed at all.
6. **Descriptive attributes are not hidden by anything in ExtraTunnel.** Occupation, gender, religion, ethnicity, political view, age: these are ordinary words and pass (81% of such spans leak in strict mode on Nemotron). A person can be identifiable from them. No tool we ran is built for this either, but it is a real limit.
7. **Over-masking.** Strict mode hides 15% of the harmless tokens on the sample; Comprehend 2%, the BERT-small tagger 2%, Presidio 6%, GLiNER 12%. In German, French, Spanish, Italian, Dutch, Swedish, Hindi and Telugu text it hides 62–86% of the harmless tokens, because the public vocabulary is English only. Strict mode is private in those languages but leaves the model little to read.
8. **Smart mode on business prose.** Direct-identifier leak rate on the sample 24% (Comprehend 25%, BERT-small tagger 23%, GLiNER 13%, strict 10%). By design smart mode lets through reference codes with no known pattern, numbers without a cue word (so most "other IDs": 66% leak), ISO dates, and addresses without a house-number pattern (50% leak). It is the right mode for code and tool output, not for letters and contracts.
9. **Smart mode and names in long texts.** In texts over 2,000 characters only sentences that contain a possible ordinary-word name go to the name model. A company called "Summit" or "First Choice" in the middle of a long smart-mode document passes unless something else in the sentence triggers the model.
10. **Speed with the accurate name model.** The accurate tier needs roughly 0.3–0.6 ms per token on this laptop, so it is used only for short texts (about 180 tokens). A 2,000-word prompt is read by the fast tier, whose own miss rate on names is higher (see the model-selection table). Short strict-mode texts (under 2,000 characters) are read whole and run at 15–70 KB/s, far below the 200–450 KB/s of long documents.
11. **Compute-at-home has one known failure.** A proportional split written as `AMT_4 * AMT_1 / (AMT_1 + AMT_2 + AMT_3)` is refused by the evaluator ("money times money"). That was the one task both ExtraTunnel arms got wrong.
12. **European number formats.** `1.250,00 €` is sealed, but the parsed value is wrong and the cents can stay visible, so sums over such amounts would be wrong. Not fixed.
13. **Things only smart mode's independent check covers.** The smart checker is a re-scan for a fixed list of patterns and for words that are only ever names. It cannot see an ordinary-word name the sealer missed. In strict mode the checker is fail-closed and can.

## Caveats on the comparison

- **Presidio was run with the spaCy model `en_core_web_md`, not its default `en_core_web_lg`**, because the large model did not fit on the disk that day. Its name recall with the large model may be somewhat better. Everything else was Presidio's default.
- **GLiNER was run from its published ONNX export with our own decoder** (`bench/runners/_onnx.py`), not through the `gliner` package, which needs PyTorch. Everything any of its 32 labels fired on was counted as masked. It was scored on the 715-document sample only, because it is slow (see the speed table).
- **Amazon Comprehend was run outside this machine** on the same sample and added with `bench/score_external.py`; its notes are in the tools table.
- **The two BERT models "alone"** are the files ExtraTunnel ships as its name model, run without any rules, for reference.
- **scrubadub and spaCy are weak baselines** for this job (scrubadub has no name detector in its default set); they are here because the brief asked for them.
- **The ai4privacy set favours tools trained on ai4privacy data.** None of the tools we managed to run was, as far as we know; LLM Guard's default model is, and it was not run.
- **Gold labels are not complete or always right.** The Gretel set labels template placeholders such as "[Employer Name]" and job titles as names; every tool "leaks" those.
- **The engine changed twice after the first held-out scoring**, and the numbers here are from the final engine. (a) A speed change that gated smart mode at every text length was taken back when the dev split showed lowercase-name misses rise from 2% to 39%; the held-out score had shown the same jump. (b) The sealer/checker sweep on the held-out documents found five documents where the two disagreed; the tokens the checker objected to were read (not the gold labels) and three small detector bugs were fixed (a card number after a slash, an identifier in brackets, a table pipe sealed as an ID). Held-out leaks were otherwise not inspected.
- **Timings were taken on a laptop that was running other builds all day.** Load average is recorded with them.

## Could not be run

See the tools table. In short: LLM Guard needs PyTorch and a 0.7 GB model and did not fit on the disk; the open-source LLM privacy proxies were not attempted for the same reason; the `gliner` Python package was replaced by the ONNX run.

## How to reproduce

```
# 0. product engine and its tests
cd app && uv venv --python 3.12 .venv && uv pip install --python .venv/bin/python -e ".[detector,dev]"
.venv/bin/python -m extratunnel.engine.detect.pull          # name models, about 140 MB, to ~/.extratunnel/models
.venv/bin/python -m pytest -q
cd ..

# 1. data (public samples are fetched; the adversarial suite is generated)
python3 bench/fetch_data.py
python3 bench/adversarial.py
python3 bench/prepare.py

# 2. run tools on the held-out split (one process each)
for t in extratunnel_strict extratunnel_smart extratunnel_strict_nomodel extratunnel_smart_nomodel extratunnel_prototype; do
  app/.venv/bin/python bench/run_tool.py --tool $t --split heldout; done
for t in ner_bert_base_uncased ner_bert_small_pii gliner_pii_edge; do     # gliner needs the ONNX file, see bench/model_select.py
  app/.venv/bin/python bench/run_tool.py --tool $t --split heldout --sample-only; done
PRESIDIO_SPACY_MODEL=en_core_web_md bash bench/setup_competitors.sh presidio     # or leave the variable out for en_core_web_lg
bash bench/setup_competitors.sh spacy
bash bench/setup_competitors.sh scrubadub

# 3. an external tool, from a predictions file (format in the script's docstring)
python3 bench/score_external.py --tool "Amazon Comprehend PII" --pred preds.jsonl

# 4. everything else
app/.venv/bin/python bench/consistency.py heldout
app/.venv/bin/python bench/latency.py
app/.venv/bin/python bench/model_select.py                  # dev split; needs the candidate ONNX files in bench/.cache/models
app/.venv/bin/python bench/usefulness.py --model haiku      # about 150 model calls through the local `claude` command
python3 bench/score.py && python3 bench/report.py           # summary.json and this file
```

`bench/score_external.py` reads JSON lines `{"id": "...", "spans": [{"start": 0, "end": 5, "label": "NAME"}]}` with character offsets (end exclusive) into the `text` of `bench/data/heldout_sample.jsonl` or any `bench/data/<dataset>_heldout.jsonl`, writes the tool into `bench/results/preds/external_<name>/`, and rebuilds `summary.json` and this page. A tool that covers only the sample is compared in the held-out sample table, where every tool is scored on exactly the same documents.

## Licences

| Thing | Licence | Used for |
| --- | --- | --- |
| `gretelai/synthetic_pii_finance_multilingual` | Apache-2.0 | evaluation data (2,500 test rows and 1,200 train rows sampled) |
| `nvidia/Nemotron-PII` | CC BY 4.0 | evaluation data (1,500 test rows and 800 train rows sampled) |
| `ai4privacy/open-pii-masking-500k-ai4privacy` | CC BY 4.0 (the repository also carries Llama community licence texts for the generating models) | evaluation data (4,000 validation rows and 2,500 train rows sampled) |
| `dslim/bert-base-NER-uncased`, ONNX conversion `Xenova/bert-base-NER-uncased` | MIT for the model; the conversion repository states no licence of its own | the accurate name model. Before shipping, export the ONNX file from the MIT weights yourselves or get the converter's terms in writing |
| `gravitee-io/bert-small-pii-detection` | Apache-2.0 | the fast name model |
| `knowledgator/gliner-pii-edge-v1.0`, `gliner-pii-small-v1.0` | Apache-2.0 | candidates and a comparison tool; not shipped |
| `ai4privacy/llama-ai4privacy-english-anonymiser-openpii` | MIT | candidate; not shipped |
| Microsoft Presidio | MIT | comparison tool |
| spaCy and `en_core_web_sm` / `en_core_web_md` | MIT | comparison tool |
| scrubadub | Apache-2.0 | comparison tool |
| onnxruntime (MIT), tokenizers (Apache-2.0), numpy (BSD) | | the product's detector runtime |
| Word lists in `app/extratunnel/data/` | see `SOURCES.txt` there (includes LGPL and CC BY-SA material inherited from the prototype) | the public vocabulary and name lists |

The datasets are synthetic and were only read, not redistributed; the prepared evaluation files in `bench/data/` contain their text, so keep the attributions above if those files are shared.
