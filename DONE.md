# Phase 2 handoff for the presenters

**Tuesday 22 December 2026, 10:40 Cairo.** Allow 15 minutes for the talk and 15 minutes for questions. Open the [offline deck](presentation/phase2.html) in Chrome. Use F for fullscreen, S for the presenter window and the arrow keys to navigate. Slide 3 has a second step. Keep the [PDF](presentation/phase2.pdf) available.

**Main finding.** AraT5 returned shorter, more precise lists. It recovered 32 exact matches beyond AraBERT’s vocabulary, including 10 occurrences never seen in training. It also recovered 142 fewer in-list matches. The clearest gain was in word overlap. The evidence for an exact F1 gain is inconclusive.

## Frozen test results

| System | Exact F1@5 | Partial F1@5 | Precision@5 | Recall@5 | GATE SemF1@5 | E5 SemF1@5 |
|---|---:|---:|---:|---:|---:|---:|
| AraBERT | 38.06 | 43.35 | 38.42 | 42.27 | 68.28 | 93.34 |
| AraT5 | 38.86 | 47.96 | 45.14 | 36.82 | 69.56 | 93.72 |
| Combined | 38.68 | 45.12 | 39.06 | 42.93 | 69.62 | 93.66 |

The comparison uses 467 held-out cases. The 95% paired intervals for AraT5 minus AraBERT were +0.80 [−0.95, +2.40] exact, +4.60 [+2.98, +6.15] partial, +1.28 [+0.19, +2.29] GATE and +0.38 [+0.13, +0.60] E5. Each difference uses unrounded paired scores. See the [main results](reports/results/combined.json), [coverage counts](reports/results/coverage_hits.json), [GATE](reports/results/semantic_gate.json) and [E5](reports/results/semantic_e5.json).

## What changed and what we checked

- Resumed LoRA on a Colab T4. Epoch 14 won on validation with 39.73 versus 36.31 for merged beams and 38.72 for AraBERT. We stopped during epoch 18 after 17 completed epochs and reloaded the best adapter. The validation score reproduced. The test outputs were generated once.
- The epoch 14 adapter and the separate epoch 17 resume state are in Google Drive under `MyDrive/arat5_phase2/2026-12-21-epoch14`. The repository still contains the original starting checkpoint. The restored run used fresh optimizer moments at epoch 5. Details are in [DECISIONS.md](DECISIONS.md).
- Reviewed training, parsing, combination, scoring and presentation code. Verified split IDs and references, recomputed exact F1 across cutoffs and partial F1@5, and checked the saved rankings against the beam votes. AraBERT reproduced 38.06. Added coverage analysis, two frozen similarity encoders and mismatched-case controls. No retraining for similarity. Both Colab sessions were released.
- Updated the project documentation and PEFT pin, checked literature review row 10 and added speaker notes. Captured every slide at 1920×1080, tested the notes popup and arrow navigation, checked the interval chart, and reviewed all 16 PDF pages. The slide timings total 15 minutes. There was no live rehearsal or projector test.
- We have no human semantic judgments and no repeated training seeds. The similarity analysis was exploratory after selection. The three deferred Phase 1 experiments, full AraT5 fine-tuning and evaluation on another court remain open.

## Ten likely questions

1. **Did AraT5 beat AraBERT?** Its exact point estimate was higher by 0.80, but the interval includes zero. The larger word-overlap gain is clearer. Combined exact F1@5 improved by 0.62 [+0.05, +1.23] over AraBERT.
2. **Why is the ceiling 52.04?** For each case, give the classifier every available correct phrase up to five. Divide twice that count by five plus the number of editor phrases, then average. Coverage alone pools all phrases and ignores the five-output limit.
3. **Why did you choose Editor + LLM labels?** AraBERT scored 36.47 with Editor labels, 38.06 with Editor + LLM labels and 36.21 with Editor + LLM labels + paraphrases. The last experiment changed the vocabulary too. We still need to hold the 926 labels fixed, merge verified synonyms and clean corrupted labels before retraining.
4. **Can AraT5 really generate unseen phrases?** In case alcd_1628 it matched مزاولة اعمال مصرفية دون ترخيص. Of 176 top-five predictions absent from training, 10 matched exactly. These counts refer to occurrences across cases.
5. **Why LoRA?** It trained 1.81% of the parameters, reducing gradient and optimizer memory. A separate Arabic sarcasm assignment with MARBERTv2 motivated the choice. We cannot infer how full fine-tuning would perform on these cases.
6. **Why epoch 14?** It was the best validation checkpoint. Epochs 15–17 were lower. We stopped manually during the next epoch. Zero patience in the results describes the scoring command, not the training schedule.
7. **How can fewer total hits give higher F1?** AraT5 returned fewer than five phrases on 317 cases. Precision divides by the actual number returned. F1 balances precision and recall per case before averaging. AraT5 lost recall but gained precision.
8. **What did combining add?** Each phrase received its saved top-ten AraBERT probability, or zero if missing, plus 0.15 times its share of the five beams. Validation selected the weight. The combination returned five phrases per case and led on exact F1@3 at 40.83.
9. **Does 93.72 mean 93.72% correct?** No. SemF1 averages the closest phrase similarities in each direction using a harmonic mean per case. E5 still scored 86.14 against other cases. GATE gave both models about 0.459 nearest similarity on the 1,436 editor phrases both missed. Neither encoder proves legal equivalence.
10. **How reliable are the results?** We paired the systems on the same 2,000 bootstrap resamples. Those intervals reflect test-case sampling only. Independent legal reviewers could judge equivalence and case support separately. Additional seeds would measure training variation.
