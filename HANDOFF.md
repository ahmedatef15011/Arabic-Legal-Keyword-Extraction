# Phase 2 handoff (2026-12-21, 18:40 Cairo)

> **Archived training plan.** Phase 2 is complete. Start with [DONE.md](DONE.md) for the results and [README.md](README.md) for setup. Use the current main branch. The training steps below are historical.

Phase 2 is the final phase. The presentation is **Tuesday 2026-12-22, 10:40 Cairo**: 15 minutes plus 15 minutes of questions. Freeze all numbers by 08:00.

## Goal
AraBERT picks keyphrases from a fixed list of 926. 46% of the test keyphrases are outside that list, so its best possible F1@5 is 52.0. AraT5 writes keyphrases, so it can go beyond the list. We train AraT5 with LoRA, compare it with AraBERT, combine the two, and present what we found.

## State
| Epoch | Validation F1@5, best beam | merged beams |
|---|---|---|
| 1 | 27.93 | 26.12 |
| 2 | 31.66 | 29.76 |
| 3 | 32.96 | 31.19 |
| 4 | 34.28 | 31.65 |

AraBERT's best on validation is 38.72. Colab dropped the session (reason unknown) before epoch 5 finished. `models/arat5v2_lora_silver/last.pt` holds the epoch-4 weights and history. The optimizer's internal averages were lost, so epoch 5 starts with a fresh optimizer at the right point of the learning-rate schedule. Later resumes restore everything.

Checked: resuming on a tiny model, the checkpoint's names and shapes against the real model, and that the dataset rebuilds identically. **Not** checked: the notebook on Colab, and the epoch-4 score after reloading. `src/combine.py` ran only on made-up AraT5 outputs.

## Steps
1. **Train.** Open the notebook in Colab with a GPU and run all cells:
   https://colab.research.google.com/github/ahmedatef15011/Arabic-Legal-Keyword-Extraction/blob/main/notebooks/train_arat5_colab.ipynb
   At most 16 more epochs, about 4 hours on a T4. It ends with `results.zip`.
2. **Add the results.** Unzip into `reports/results/`, commit, push to `phase2-arat5`.
3. **Finish the deck** (`presentation/phase2/`; `python presentation/phase2/build.py` writes the single offline file `presentation/phase2.html`).
   - `slides.html`: slides 1-6 are written, with speaker notes in `<aside>`. The results slides go at `<!--RESULTS-->`.
   - `results_template.html`: those results slides. Replace every `TITLE_`, `TEXT_` and `N_` (notes) placeholder using the real numbers. The charts read `reports/results/*.json`.
   - `slides.js` needs three constants from AraT5's real test output for case `alcd_2030`: `T5_2030` (best beam, string), `T5_BEAMS` (its 5 beams), `T5_LIST` (its merged top 5). Take them from `generations_arat5v2_lora_silver_test.json`.
   - Still to write: real examples (`alcd_2030`, a hit; `alcd_530`, a miss for AraBERT), limits and future work, takeaway. About 14 slides in total.
   - Then a PDF backup, and look at every slide in a browser at 1920x1080. The combine slide's interval chart may cut long labels. Printing and the notes window (`S`) are untested.
4. **Docs.** Update README, STATUS and `docs/project_plan.md` with the results and new names; check row 10 of `docs/literature_review.md`; add `peft` to `requirements-lock.txt`.
5. Review the code changes; no review has been done yet.

## Decisions already made
- AraBERT is not retrained. LoRA only, no full fine-tuning.
- Same training cases, validation, test and metrics as AraBERT. Choices use validation only; the test set is scored once, at the end.
- If AraT5 loses to AraBERT, the slides say so.
- Names shown to people: **Editor labels** (code: gold), **Editor + LLM labels** (silver), **Editor + LLM labels + paraphrases** (augmented). Do not show gold/silver/augmented. File and code names stay.
- Do not repeat the Phase 1 presentation. Explain what is new, how it improved and why each choice was made.
- Why LoRA: in a **separate** assignment (Arabic sarcasm, MARBERTv2) LoRA scored macro-F1 0.763 ± 0.003 against 0.769 ± 0.004 for full fine-tuning, in 2.0 instead of 5.0 minutes, with 13.4 instead of 654 MB. Always say it is a different task and model.
- Promised in Phase 1 but not done, to be said openly as future work: merging synonyms, re-testing paraphrases with a fixed 926-label list, and cleaning the corrupted keyphrases. They need AraBERT retraining. Also future work: full fine-tuning and more seeds.

## Numbers for the slides (AraBERT, test set)
- F1@5 exact / partial: Editor 36.47 / 40.73; Editor + LLM **38.06 / 43.35**; with paraphrases 36.21 / 42.86.
- Of 2,425 test keyphrases: 1,319 are in the list (54%), 316 are in training under 5 uses (13%), 790 are never in training (33%).
- It finds 68.0% of the keyphrases in its list. By training uses: 100+ 82.1%, 20-99 62.2%, 5-19 27.9%.
- By place in the editor's list: 1st 79.9%, 2nd 54.2%, 3rd 34.6%, 4th 16.3%, 5th or later 10.7%.
- 34.6% of its wrong predictions share a word with a correct keyphrase. 14 test cases (3%) have corrupted keyphrases.
- LoRA trains 6,782,976 of 374,291,712 parameters (1.81%): rank 16, alpha 32, dropout 0.1, learning rate 1e-3, 5 beams.
