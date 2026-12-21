---
language:
- ar
license: other
task_categories:
- text-classification
tags:
- legal
- keyphrases
- arabic
- multi-label
pretty_name: Arabic Legal Keyphrases
configs:
- config_name: default
  data_files:
  - split: train
    path: data/train.parquet
  - split: validation
    path: data/validation.parquet
  - split: test
    path: data/test.parquet
- config_name: paraphrases
  data_files:
  - split: train
    path: data/paraphrases.parquet
- config_name: glm5_validation_labels
  data_files:
  - split: validation
    path: data/glm5_validation_labels.parquet
---

# Arabic Legal Keyphrases

Saudi Board of Grievances court cases with the keyphrases (`الموضوعات`) a legal editor would assign, ordered from general to specific. Built for keyphrase assignment: given a case summary, predict its keyphrases.

{total} cases: {train} train, {val} validation, {test} test.

## Sources

| Source | Cases here | Keyphrases | License |
|---|---|---|---|
| ALCD: Zarbah, Wali & Alahmadi, *Data in Brief* 2026 ([Kaggle](https://www.kaggle.com/datasets/sohaasiri/arabic-lega-case-dataset)) | 3,104 | written by human editors | Open Database License |
| Board of Grievances corpus (BoG): Sayed, Aboutabl & Ghoneim, *Data* (MDPI) 2025 ([GitHub](https://github.com/0marTarek/Arabic-legal-Summarization-and-classification)) | {bog} | written by an LLM (GLM-5) | none stated by the source |

Both sources come from the same court. Please cite both papers if you use this data.

## Splits

- **train** ({train}): {alcd} ALCD cases with human keyphrases + {bog} BoG cases with LLM keyphrases (`label_origin` = `human` or `llm`). Use only the `human` rows for the "Editor labels" setting.
- **validation** / **test**: ALCD only, human keyphrases only. The split is by groups of near-duplicate cases, so copies of one case never appear in two splits.

## Building steps

1. Text cleaning: Unicode NFKC, tatweel removed, whitespace collapsed; keyphrases split on dashes and `؛ ; :`, 1–6 words each, duplicates removed.
2. Removed: summaries under 15 words, ALCD rows without keyphrases, exact duplicates, BoG cases that are near-copies (TF-IDF cosine ≥ 0.90) of an ALCD case, and BoG cases similar (≥ 0.80) to any validation or test case.
3. LLM keyphrases for BoG: GLM-5 with a 300-keyphrase controlled vocabulary and 3 similar ALCD training cases as examples. Checked on the validation set against human keyphrases: F1@5 35.4 exact, 44.9 partial (labels in the `glm5_validation_labels` config).
4. Paraphrases (`paraphrases` config): one GLM-5 paraphrase of each training summary, same facts and legal terms; it keeps the keyphrases of the case with the same `id`.

## Columns

`id`, `source` (alcd/bog), `summary`, `text` (full text; `text_truncated` marks texts cut at Excel's 32,767-character cell limit), `keyphrases` (list), `label_origin`, `category`/`category_en` (ALCD, 47 classes), `super_class`/`sub_class` (BoG), `n_tokens`.

## Baseline

AraBERT (`aubmindlab/bert-base-arabertv02`) as a multi-label classifier over keyphrases used at least 5 times in train, tested on the test split: F1@5 36.5 (trained on human rows only) and 38.1 (trained on all train rows); with paraphrases added, 36.2.
