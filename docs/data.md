# Data: sources, merging, cleaning, labelling

Rebuild: `python -m src.build_dataset` → `data/processed/cases.parquet` + `reports/data_stats.json` (~30 s, deterministic, seed 42).

## Sources

| | ALCD | Board of Grievances (BoG) |
|---|---|---|
| Paper | Zarbah, Wali & Alahmadi, Data in Brief 2026 | Sayed, Aboutabl & Ghoneim, Data (MDPI) 2025 |
| File | `data/raw/alcd.xlsx` | `data/raw/bog.xlsx` (from github.com/0marTarek/Arabic-legal-Summarization-and-classification) |
| Court | Saudi Board of Grievances | Saudi Board of Grievances (same court) |
| Rows | 3,170 | 9,699 |
| Keyphrases | Yes, written by editors (`الموضوعات`) | **No** |
| Other fields | summary, full text, category (47) | facts, reasons, summary, super class, sub class (75) |

Both files are hashed (SHA-256) in `reports/data_stats.json`, so a changed input is detected.

## Schema mapping

Both files are mapped to one table: `id, source, summary, text, keyphrases, label_origin, category, category_en, super_class, sub_class, text_truncated, n_tokens, group, split`.
- ALCD: `text` = `النص`; `keyphrases` = `الموضوعات` split into phrases.
- BoG: `text` = facts + reasons; `keyphrases` empty until the LLM labels them.
- `label_origin` is `human` for ALCD and `llm` for BoG rows labelled by the LLM.

## Text cleaning (`src/text.py`)
- Unicode NFKC normalization, remove tatweel (ـ), collapse whitespace.
- Remove the leftover heading "الملخص" at the start of summaries.
- For matching only (not for the model input): remove diacritics, unify أ/إ/آ/ٱ → ا and ى → ي.
- Keyphrases: split the `الموضوعات` field on dashes, `؛ ; :` and newlines; keep phrases of 1–6 words; remove repeats, keeping order (editors list general → specific).
  Result: about 5.1 keyphrases per case, 6,467 different phrases, only 392 used 5 or more times.
- Excel cells stop at 32,767 characters, so 76 ALCD and 109 BoG full texts may be cut off. They are flagged (`text_truncated`), not dropped. The model uses the summary, which is never cut off.

## Merge and cleaning steps (counts from `reports/data_stats.json`)

| Step | Rule | ALCD | BoG |
|---|---|---|---|
| Raw | | 3,170 | 9,699 |
| 1. Short summaries | fewer than 15 Arabic words | −20 | −7 |
| 2. No keyphrases | ALCD rows with an empty keyphrase field | −24 | – |
| 3. Exact duplicates | same normalized summary; ALCD kept over BoG | −22 | −1,385 |
| 4. Cross-source near-duplicates | BoG summary with TF-IDF cosine ≥ 0.90 to an ALCD summary = same decision published twice; BoG copy dropped, its sub-class copied onto the ALCD row | – | −916 |
| 5. Leakage guard | BoG rows with cosine ≥ 0.80 to any validation/test case | – | −6 |
| **Final** | | **3,104** | **7,385** |

**Total: 10,489 cases.** Median summary length is 104 words.

## Splits
- Only ALCD has human labels, so only ALCD is used for validation and test.
- Near-duplicates inside a source are grouped (connected components at cosine ≥ 0.90; 26 groups larger than one case). ALCD is split 70/15/15 **by group** (GroupShuffleSplit, seed 42), so copies of one case cannot land in both train and test.

| Split | ALCD | BoG | Total |
|---|---|---|---|
| Train | 2,171 | 7,385 | 9,556 |
| Validation | 466 | 0 | 466 |
| Test | 467 | 0 | 467 |

## LLM labelling of BoG — `src/llm.py label`
- Model: `zai.glm-5` (GLM-5, via AWS Bedrock). When a batch fails, the fallback is `moonshotai.kimi-k2.5`. Each output row records the model that produced it.
- Prompt (Arabic): write 3–7 keyphrases from general to specific, in ALCD's style. The prompt gives:
  - **controlled vocabulary**: the 300 most frequent ALCD training keyphrases, to reuse when they fit;
  - **few-shot examples**: for each case, its 3 most similar ALCD training cases (TF-IDF), with their human keyphrases.
- Only training data is used in prompts. The test set is never sent to the LLM.
- **Quality check:** the same procedure labelled all 466 validation cases and was scored against the human labels: F1@5 **35.4** exact / **44.9** partial, P@3 50.1 (`reports/results/llm_annotator_val.json`). These labels are noisy but useful. Validation labels are never used for training.
- Coverage: 7,385 of 7,385 BoG cases labelled (`data/llm/label.jsonl`).

## LLM paraphrasing — `src/llm.py paraphrase`
- One Arabic paraphrase per training case (ALCD + BoG train). The prompt asks for different wording and sentence order while keeping the facts, parties, claims, ruling and legal terms unchanged, adding or removing nothing and keeping a similar length.
- A paraphrase keeps the keyphrases of its original case and is used for training only (`id` + `_para`).

## Training variants (`src/data.py`)

| Variant | Training data | Validation / test |
|---|---|---|
| Editor labels (`gold`) | ALCD train (human labels) | ALCD (human) |
| Editor + LLM labels (`silver`) | the above + BoG with LLM labels | ALCD (human) |
| Editor + LLM labels + paraphrases (`augmented`) | the above + one paraphrase per case | ALCD (human) |
