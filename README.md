# Arabic Legal Keyphrase Assignment

Given the summary of a Saudi court case, predict the keyphrases a legal editor would assign to it (`الموضوعات`), ordered from general to specific.

The final phase compares a classifier with a fixed list, an Arabic text generator and a combination of both. The main measure is exact F1@5. Open the [offline presentation](presentation/phase2.html), [PDF backup](presentation/phase2.pdf) or [discussion guide](DONE.md).

- **Project plan (overview, roadmap, risks): [`docs/project_plan.md`](docs/project_plan.md)**
- Data, merging and cleaning: [`docs/data.md`](docs/data.md)
- Literature review: [`docs/literature_review.md`](docs/literature_review.md)
- Current progress: [`STATUS.md`](STATUS.md)
- Processed dataset (private): [huggingface.co/datasets/BeastMaster62/arabic-legal-keyphrases](https://huggingface.co/datasets/BeastMaster62/arabic-legal-keyphrases), exported with `python -m src.export_hf --repo BeastMaster62/arabic-legal-keyphrases`

## Final comparison

We chose the checkpoint, decoding rule and combination weight on 466 validation cases. The 467 test cases have editor references. The table shows percentages or scores on a 100-point scale, averaged over cases.

| System | Exact F1@5 | Word-overlap F1@5 | Precision@5 | Recall@5 | Exact F1@3 |
|---|---:|---:|---:|---:|---:|
| AraBERT | 38.06 | 43.35 | 38.42 | 42.27 | 40.47 |
| AraT5, best beam | 38.86 | 47.96 | 45.14 | 36.82 | 38.94 |
| Combined | 38.68 | 45.12 | 39.06 | 42.93 | 40.83 |

AraT5 led on exact F1@5 by 0.80 points over AraBERT. The paired 95% interval [−0.95, +2.40] includes zero. The word-overlap gain was 4.60 points [+2.98, +6.15]. Paired differences use unrounded case scores. Combined exact F1@5 gained 0.62 [+0.05, +1.23] over AraBERT. These intervals use 2,000 paired case resamples and do not capture training variability.

AraT5 returned fewer than five phrases in 317 cases. Its 1,807 predictions included 755 in-list matches, 22 rare matches and 10 matches never seen in training. AraBERT returned 2,335 phrases and matched 897. Scores use the actual number returned up to the cutoff, which matters when comparing precision. See [paired scores](reports/results/combined.json) and [hit counts](reports/results/coverage_hits.json).

## What changes when wording differs?

Exact scoring compares normalized Arabic phrases. Partial scoring gives each prediction the best token F1 among unused editor phrases. It rewards overlap even when a qualifier changes the meaning.

As an exploratory check, we adapted [KPEval](https://aclanthology.org/2024.findings-acl.117/) with two frozen encoders. For each prediction take its highest cosine similarity to any reference, then average. Reverse the direction for recall. Take the harmonic mean per case and average across cases. Similarities are clipped to [0, 1]. The same phrase can be the nearest match more than once. No threshold turns similarity into correctness.

| SemF1@5 encoder | AraBERT | AraT5 | Combined | AraT5 minus AraBERT (95% interval) | AraT5 against other cases |
|---|---:|---:|---:|---:|---:|
| [GATE-AraBERT](reports/results/semantic_gate.json) | 68.28 | 69.56 | 69.62 | +1.28 [+0.19, +2.29] | 32.35 |
| [Multilingual E5](reports/results/semantic_e5.json) | 93.34 | 93.72 | 93.66 | +0.38 [+0.13, +0.60] | 86.14 |

Compare systems within a row. We shifted the reference lists by 20 nonzero offsets to measure background similarity. E5 assigned a cosine of 0.9154 to انتفاء الضرر and الضرر الاحتمالي despite the distinction between absence of harm and potential harm. On the 1,436 editor phrases neither standalone system matched exactly, GATE gave mean nearest similarities of 0.45915 for AraBERT and 0.45898 for AraT5. There is little evidence here that generation rescued the meaning of those shared misses. Human judgments are still needed.

## Training data comparison

| AraBERT training set | Rows | Labels | Exact F1@5 | Partial F1@5 |
|---|---:|---:|---:|---:|
| Editor labels | 2,171 | 280 | 36.47 | 40.73 |
| Editor + LLM labels | 9,556 | 926 | 38.06 | 43.35 |
| Editor + LLM labels + paraphrases | 19,112 | 1,728 | 36.21 | 42.86 |

The second run added 7,385 Board of Grievances cases labeled by GLM-5. The paraphrase run also changed the vocabulary, so it cannot isolate the effect of wording. The new comparison kept Editor + LLM labels throughout.

## How the systems work

- AraBERT assigns probabilities to phrases used at least five times in training. A fixed list of 926 covers 1,319 of 2,425 editor phrases. A perfect five-label picker reaches at most 52.04 exact F1@5. See [coverage](reports/results/coverage.json).
- AraT5v2 generates comma-separated phrases. LoRA trained 6,782,976 of 374,291,712 parameters. At epoch 14, the best beam scored 39.73 validation exact F1@5 and merged beams scored 36.31. The best beam won. [Training history](reports/results/arat5v2_lora_silver.json) and [restart details](DECISIONS.md).
- The combination adds 0.15 times the fraction of beams containing a phrase to its saved top-ten AraBERT probability, using zero for absent candidates. Validation exact F1@5 reached 39.71.

## Reproduction

Build the offline deck with `python presentation/phase2/build.py`. It reads existing JSON and fonts. No model is required. Use the arrow keys to navigate, S for speaker notes and F for fullscreen.

The [training notebook](notebooks/train_arat5_colab.ipynb) documents the Colab workflow. The final run used the CLI and stopped manually after 17 completed epochs. The repository checkpoint is the earlier starting point. Running the notebook again would train a new continuation. The published scores need no rerun.

On Colab with the prepared corpus, `python -m src.combine` and `python -m src.coverage_hits` analyze saved outputs. For the optional similarity check, install `sentence-transformers==5.7.0` in a separate Colab session and run `python -m src.semantic_eval`. It needs only the [saved prediction lists](reports/results/predictions_combined.json) and downloads the two evaluation encoders to that runtime. No fine-tuning occurs.

## Original Phase 1 setup

Python 3.14 on Linux with an NVIDIA GPU (RTX 4060 8 GB tested). The local environment is documented in `requirements-lock.txt`.

```sh
python -m venv .venv
.venv/bin/pip install -r requirements.txt
```

Raw data is in `data/raw/`:
- `alcd.xlsx`: ALCD, from [Kaggle](https://www.kaggle.com/datasets/sohaasiri/arabic-lega-case-dataset).
- `bog.xlsx`: the Board of Grievances corpus, from github.com/0marTarek/Arabic-legal-Summarization-and-classification.

The LLM steps read `BEDROCK_BASE_URL` and `BEDROCK_API_KEY` (or `GEMINI_API_KEY`) from `.env`, which is not tracked by git.
