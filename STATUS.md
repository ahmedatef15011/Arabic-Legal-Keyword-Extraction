# Phase 2 status

Final evaluation completed on 21 December 2026. The presentation is Tuesday 22 December at 10:40 Cairo. Allow 15 minutes for the talk and 15 for questions.

- [Offline slides](presentation/phase2.html) and [PDF backup](presentation/phase2.pdf)
- [Scores and discussion questions](DONE.md)
- [Run decisions](DECISIONS.md) and [project plan](docs/project_plan.md)

Phase 1 compared Editor labels, Editor + LLM labels and Editor + LLM labels + paraphrases. Phase 2 kept Editor + LLM labels and the original editor validation and test splits. AraBERT stayed unchanged.

Epoch 14 and best-beam decoding won on validation at 39.73 exact F1@5. The combination weight of 0.15 came from validation. We stopped during epoch 18 after three lower completed epochs. The two Colab runtimes used for training and similarity scoring have been released.

| Test measure | AraBERT | AraT5 | Combined |
|---|---:|---:|---:|
| Exact F1@5 | 38.06 | 38.86 | 38.68 |
| Partial F1@5 | 43.35 | 47.96 | 45.12 |
| GATE SemF1@5 | 68.28 | 69.56 | 69.62 |
| E5 SemF1@5 | 93.34 | 93.72 | 93.66 |

AraT5 produced shorter lists and recovered 32 matches outside the classifier vocabulary. Its exact gain has a paired 95% interval of [−0.95, +2.40]. Both frozen encoders gave a small positive difference. No human review established legal equivalence.

No further training is planned for this presentation. Synonym consolidation, a controlled paraphrase rerun, corrupted-label cleanup, full fine-tuning and multiple seeds remain future work.
