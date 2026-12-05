# Arabic Legal Keyphrase Assignment

Given the summary of a Saudi court case, predict the keyphrases a legal editor would assign to it (`الموضوعات`), ordered from general to specific.

About 90% of these keyphrases never appear word-for-word in the case text, so the task is **keyphrase assignment**: a multi-label choice from a learned keyphrase vocabulary. Extracting words from the text cannot reach most of them.

- **Project plan (overview, roadmap, risks): [`docs/project_plan.md`](docs/project_plan.md)**
- Data, merging and cleaning: [`docs/data.md`](docs/data.md)
- Literature review: [`docs/literature_review.md`](docs/literature_review.md)
- Current progress: [`STATUS.md`](STATUS.md)
- Processed dataset (private): [huggingface.co/datasets/BeastMaster62/arabic-legal-keyphrases](https://huggingface.co/datasets/BeastMaster62/arabic-legal-keyphrases), exported with `python -m src.export_hf --repo BeastMaster62/arabic-legal-keyphrases`

## Pipeline

| Step | Command | Output |
|---|---|---|
| 1. Merge and clean ALCD + Board of Grievances (10,489 cases) | `python -m src.build_dataset` | `data/processed/cases.parquet`, `reports/data_stats.json` |
| 2. LLM silver labels (validation check, then BoG) | `python -m src.llm label --split val --model zai.glm-5`<br>`python -m src.llm label --source bog --model zai.glm-5` | `data/llm/label.jsonl` |
| 3. LLM paraphrases of training cases | `python -m src.llm paraphrase --model zai.glm-5` | `data/llm/paraphrase.jsonl` |
| 4. Main model: AraBERT multi-label (pretrained Arabic transformer, fine-tuned) | `python -m src.train_bert --variant {gold,silver,augmented}` | `models/`, `reports/results/bert-base-arabertv02_<variant>.json` |

AraBERT (`aubmindlab/bert-base-arabertv02`) reads the case summary (first 256 sub-words) and outputs one probability per keyphrase in the vocabulary (keyphrases used at least 5 times in training). The top 5 are the prediction. Loss: binary cross-entropy weighted towards rare keyphrases; early stopping on validation F1@5.

`src/train_bilstm.py` (a BiLSTM trained from scratch, same labels and metrics) is ready but was not run; it is future work.

Training variants:
- **gold**: ALCD human labels only.
- **silver**: gold plus BoG cases labelled by the LLM.
- **augmented**: silver plus one LLM paraphrase per training case.

Validation and test are always ALCD human labels.

## Evaluation (`src/metrics.py`)

The scores are Precision, Recall and F1 at 3 and 5 predicted keyphrases, averaged over cases:
- **Exact**: a predicted keyphrase counts only if it matches a gold keyphrase after normalization.
- **Partial**: a predicted keyphrase gets credit for the words it shares with a gold keyphrase.

Every gold keyphrase counts, including ones the model can never predict because they are outside its vocabulary. `gold_in_vocab_pct` reports how many of the gold keyphrases are inside the vocabulary.

## Results (test set, 467 ALCD cases with human keyphrases)

| AraBERT trained on | Training rows | Keyphrase vocabulary | Test keyphrases inside vocabulary | F1@5 exact | F1@5 partial | F1@3 exact | P@3 exact |
|---|---|---|---|---|---|---|---|
| gold | 2,171 | 280 | 48.2% | 36.5 | 40.7 | 39.2 | 51.8 |
| **silver** | 9,556 | 926 | 54.4% | **38.1** | **43.4** | **40.4** | **52.7** |
| augmented | 19,112 | 1,728 | 58.5% | 36.2 | 42.9 | 37.8 | 49.5 |
| *GLM-5 labeller (validation set, reference)* | few-shot prompt | – | – | 35.4 | 44.9 | 38.2 | 50.1 |

**Final model: AraBERT trained on silver.**

## Findings

1. **The keyphrases are assigned, not extracted.** About 90% of ALCD keyphrases do not appear in the case text, so we treated the task as choosing keyphrases from a vocabulary (multi-label classification), as done for legal descriptors in EURLEX57K (Chalkidis et al., 2019).
2. **Gold alone is too small.** With 2,171 training cases only 280 keyphrases occur 5 or more times, and these cover only 48% of the keyphrases in the test set. Whatever the model, more than half of the answers are out of reach.
3. **LLM labels help (silver).** We added 7,385 cases from the same court (BoG) and had GLM-5 label them, after checking its labels against the human ones on the validation set (F1@5 35.4). Training on these noisy labels improved every score: +1.6 F1@5 exact, +2.7 partial. The vocabulary grew to 926 keyphrases (54% of test keyphrases). AraBERT ends up better than the LLM that labelled its data (38.7 vs 35.4, both on validation).
4. **LLM paraphrases do not help (augmented).** One paraphrase per case doubled the data but lowered the scores (−1.9 F1@5 exact vs silver). A likely reason: each copy counts its keyphrases twice, so rare keyphrases cross the 5-use threshold and the vocabulary grows to 1,728 labels; the 802 added ones each have only 3–4 real examples. More data of the same text adds noise labels, not new information.
5. **Partial match is always higher than exact** (43.4 vs 38.1 for silver): many wrong predictions share words with the correct keyphrase (e.g. a more general or more specific form of the same topic).
6. **The silver gain is not test-set luck.** A paired bootstrap over the 467 test cases (2,000 resamples, `python -m src.evaluate`, `reports/results/bootstrap_test.json`) gives silver − gold = +1.6 F1@5 exact, 95% CI [+0.5, +2.7]; augmented − silver = −1.9, CI [−3.0, −0.8]. This covers test-set sampling only, not training randomness (one seed).
7. **Some ALCD keyphrases are corrupted.** 14 test cases (3%), 56 gold training cases and 9 vocabulary labels contain fragments of the judgment text instead of keyphrases (`ه`, `في`, `وتاريخ`, `لعام ه ...`). Without those 14 test cases the scores rise slightly (silver 38.8 / 44.2) and the ranking is unchanged. Cleaning them out and retraining is planned for Phase 2.

Notes: the silver run stopped at its 25-epoch limit with the best validation score at epoch 24, so it may improve slightly with more epochs. All runs use seed 42 (one run each).

## Future work
- Generate keyphrases with AraT5 (Nagoudi et al., 2022) to reach keyphrases outside the vocabulary (the remaining ~46%).
- Compare with a non-pretrained model (BiLSTM, `src/train_bilstm.py`) to measure the effect of Arabic pretraining.
- Try a legal-domain model (AraLegal-BERT).

## Setup

Python 3.14 on Linux with an NVIDIA GPU (RTX 4060 8 GB tested). The exact versions used are in `requirements-lock.txt`.

```sh
python -m venv .venv
.venv/bin/pip install -r requirements.txt
```

Raw data is in `data/raw/`:
- `alcd.xlsx`: ALCD, from [Kaggle](https://www.kaggle.com/datasets/sohaasiri/arabic-lega-case-dataset).
- `bog.xlsx`: the Board of Grievances corpus, from github.com/0marTarek/Arabic-legal-Summarization-and-classification.

The LLM steps read `BEDROCK_BASE_URL` and `BEDROCK_API_KEY` (or `GEMINI_API_KEY`) from `.env`, which is not tracked by git.

With 8 GB of VRAM shared with other apps, train AraBERT in low-memory mode:

```sh
PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True python -m src.train_bert --variant gold --low-mem --batch-size 8 --accum 2
```

The first Phase 1 attempt, which was rejected, is kept on the branch `phase1-v1`.
