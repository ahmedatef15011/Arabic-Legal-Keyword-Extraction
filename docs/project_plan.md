# Project Plan

The whole project on one page: what we are building, what Phase 1 delivered, and what comes next.

## 1. Problem and goal

Saudi court decisions are published with a short list of keyphrases (`الموضوعات`) written by legal editors, ordered from general to specific, for example `عقد العمل – إنهاء عقد العمل – تعويض`. Writing them by hand is slow, and most published cases have none (the 9,699 Board of Grievances cases we collected have no keyphrases at all).

**Goal:** given the summary of an Arabic court case, automatically produce the keyphrases an editor would assign.

**Use case:** a searchable archive. A lawyer or researcher can find related cases by keyphrase (e.g. all cases tagged `تعويض`) and see a case's main topics before opening it.

**End product:**
1. A trained model that assigns keyphrases to any Arabic case summary.
2. A small demo: paste a case and get its keyphrases; search the 10,489 cases by keyphrase.
3. A final report with the evaluation.

## 2. How keyphrases are decided

- About 90% of the editors' keyphrases do not appear word-for-word in the case text, so they cannot be extracted from it.
- We therefore treat the task as **keyphrase assignment**: the model chooses from a vocabulary of keyphrases that editors used at least 5 times in the training data.
- The model gives each keyphrase in the vocabulary a probability; the **top 5** are the answer (top 3 is also reported).
- They are scored against the editors' keyphrases on cases the model never saw (exact match and word-overlap match).

## 3. Roadmap

| Phase | Goal | Work | Status |
|---|---|---|---|
| **1. Data, first model, plan** | A working model and a clear plan | Literature review (12 papers). Merge ALCD + Board of Grievances into 10,489 cleaned cases. LLM labels for the 7,385 unlabelled cases (checked against human labels). Train and test AraBERT on gold, silver and augmented data. | **Done** |
| **2. Better models** | Reach the keyphrases outside the vocabulary and understand the errors | AraT5 generation model; error analysis; combine the best of assignment and generation. | Next |
| **3. System and final report** | A usable result | Demo app (tagging + search), final evaluation, report and presentation. | Last |

### Phase 1 results (done)

AraBERT tested on 467 cases with human keyphrases:

| Training data | F1@5 exact | F1@5 partial |
|---|---|---|
| gold (2,171 human-labelled cases) | 36.5 | 40.7 |
| **silver** (+ 7,385 LLM-labelled cases) | **38.1** | **43.4** |
| augmented (+ 1 LLM paraphrase per case) | 36.2 | 42.9 |

Silver is the current best model. LLM labels helped; paraphrases did not (details in the README "Findings").

### Phase 2: better models

1. **AraT5 generation.** Fine-tune AraT5 (Nagoudi et al., 2022) to *write* the keyphrase list as text instead of choosing from a fixed list. Even with silver data, 46% of test keyphrases are outside AraBERT's vocabulary; generation is the only way to reach them (Meng et al., 2017). Same data, same test set and metrics, so it compares directly with AraBERT.
2. **Error analysis.** On the test set, check which keyphrases each model gets wrong: general vs specific, frequent vs rare, in vocabulary vs not, and by case category. This tells us where each model is useful.
3. **Combine.** Use AraBERT for keyphrases inside the vocabulary and AraT5 for the rest, if the error analysis shows they are good at different things.

**Success:** AraT5 or the combination beats AraBERT silver (F1@5 38.1 exact / 43.4 partial) on the same test set.

### Phase 3: system and final report

1. **Tag all cases** with the best model (the 7,385 BoG cases currently have only LLM labels).
2. **Demo** (a simple web app, e.g. Gradio):
   - *Tag*: paste an Arabic case summary → ranked keyphrases with confidence.
   - *Search*: pick or type a keyphrase → matching cases with their summaries.
3. **Final evaluation and report:** all models on the same test set, examples of good and bad predictions, limitations.

## 4. Risks and how we handle them

| Risk | Plan |
|---|---|
| LLM labels are noisy | Already measured against human labels (F1@5 35.4); the test set is always human-labelled, so noise cannot inflate the scores. |
| AraT5 is larger than AraBERT; the laptop GPU has 8 GB | Small batch with gradient accumulation; otherwise free Kaggle GPUs (30 h/week). |
| Generated keyphrases are worded slightly differently from the editors' | The partial (word-overlap) metric gives credit for these; we report both. |
| Only 3,104 cases have human keyphrases | Validation and test use human labels only; the training data is extended with LLM labels, which Phase 1 showed helps. |

## 5. Where things are

- Data, merging and cleaning: [`data.md`](data.md)
- Literature review: [`literature_review.md`](literature_review.md)
- Code, commands and results: [`../README.md`](../README.md)
