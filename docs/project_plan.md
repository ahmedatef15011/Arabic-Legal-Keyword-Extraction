# Project Plan

The final study compares automatic keyphrase suggestions with legal editors’ choices.

## 1. Problem and goal

Saudi court decisions are published with a short list of keyphrases (`الموضوعات`) written by legal editors, ordered from general to specific, for example `عقد العمل – إنهاء عقد العمل – تعويض`. Writing them by hand is slow, and most published cases have none (the 9,699 Board of Grievances cases we collected have no keyphrases at all).

**Goal:** given the summary of an Arabic court case, automatically produce the keyphrases an editor would assign.

**Use case:** a searchable archive. A lawyer or researcher can find related cases by keyphrase (e.g. all cases tagged `تعويض`) and see a case's main topics before opening it.

## 2. Completed work

Phase 1 compared AraBERT using Editor labels, Editor + LLM labels and Editor + LLM labels + paraphrases. The middle setting had the highest exact F1@5 at 38.06. The original classifier could select only 926 phrases.

Phase 2 was the final phase. We kept the same cases and compared free generation with classification. Validation selected epoch 14, the best beam and a combination weight of 0.15. All comparisons used the same test references.

| Test system | Exact F1@5 | Word-overlap F1@5 | Exploratory GATE SemF1@5 |
|---|---:|---:|---:|
| AraBERT | 38.06 | 43.35 | 68.28 |
| AraT5 | 38.86 | 47.96 | 69.56 |
| Combined | 38.68 | 45.12 | 69.62 |

The generator recovered 32 out-of-list matches but missed more familiar phrases. Its exact gain over AraBERT remains uncertain. Both embedding encoders measured a small improvement in similarity. The [full comparison](../README.md) explains the mismatched-case control and paired intervals.

## 3. Remaining questions

We deferred synonym consolidation, the fixed-vocabulary paraphrase experiment and corrupted-label cleanup. Each needs a fresh AraBERT comparison. Future work also includes independent legal review, full fine-tuning of AraT5 and additional seeds. The proposed search demo and corpus-wide deployment remain outside the completed evaluation.

## 4. Project files

- [Data preparation](data.md)
- [Literature review](literature_review.md)
- [Decisions](../DECISIONS.md)
- [Final presentation](../presentation/phase2.html)
