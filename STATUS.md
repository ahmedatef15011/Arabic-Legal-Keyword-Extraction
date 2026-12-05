# Status (2026-12-04, Friday)

Phase 1 redo after Dr Walaa rejected the first version ("no model", unclear plan, no literature review). Due **Sunday 2026-12-06**.

## Plan (agreed)
- Task: **keyphrase assignment**. ALCD keyphrases (`الموضوعات`) are written by editors and ~90% do not appear in the text, so the model picks from a keyphrase vocabulary (multi-label) instead of extracting words.
- Data: ALCD (human labels) + Board of Grievances (BoG) cases → 10,489 rows. BoG has no keyphrases, so an LLM labels them ("silver" labels). One LLM paraphrase per training case ("augmented").
- Model: **AraBERT multi-label**; final = trained on silver. The comparison is between training data (gold / silver / augmented), not between models. TF-IDF + LR was dropped (Dr Walaa: featurization, not a model). BiLSTM (`src/train_bilstm.py`, not run) and AraT5 generation are future work.
- Experiment: train on gold vs silver vs augmented, always test on ALCD human labels.
- Literature review: 12 papers in 4 groups (`docs/literature_review.md`).
- Whole-project plan (Phase 1 done → Phase 2 AraT5 + error analysis → Phase 3 demo + report): `docs/project_plan.md`.
- Presentation: PowerPoint, built **last**.

## Done
| Step | Result |
|---|---|
| Merge + clean (`src/build_dataset.py`) | 10,489 rows: ALCD 3,104 + BoG 7,385. Train 9,556 / val 466 / test 467 (val/test are ALCD only). `reports/data_stats.json` |
| LLM annotator check: GLM-5 vs human labels, on val | F1@5 35.4 exact / 44.9 partial (`reports/results/llm_annotator_val.json`) |
| Silver labels for all 7,385 BoG cases | `data/llm/label.jsonl` |
| Paraphrases for all 9,556 train cases | `data/llm/paraphrase.jsonl` |
| AraBERT, gold | Test F1@5 **36.5** exact / 40.7 partial, F1@3 39.2, P@3 51.8 (best epoch 14) |
| AraBERT, silver | Test F1@5 **38.1** exact / 43.4 partial, F1@3 40.4, P@3 52.7; 926 labels, 54% of gold keyphrases in vocab |
| AraBERT, augmented | Test F1@5 **36.2** exact / 42.9 partial, F1@3 37.8, P@3 49.5; 1,728 labels (paraphrases inflate the vocabulary), 58.5% in vocab |
| Literature review, `docs/data.md`, README | Written |

## Findings
Bootstrap CI silver − gold +1.6 [+0.5, +2.7]; 3% of test cases have corrupted keyphrases (ranking unchanged without them). Examples: `reports/results/predictions_*.json`.
See README "Findings": silver best (+1.6 F1@5 exact over gold); paraphrases hurt (−1.9) because duplicated keyphrase counts inflate the vocabulary to 1,728 labels.

## Left
1. Review the deck `presentation/phase1.pptx` (8 slides, ~5 min; built by `presentation/build_deck.js`).
2. Phase 2: remove corrupted ALCD keyphrases and retrain; more seeds; AraT5.

## Notes
- LLM: Bedrock Mantle (`zai.glm-5`, billed to AWS). Key in `.env` (gitignored). Gemini's free tier is only 20 requests/day/model, so it isn't used.
- Installing packages needs the mirror: `uv pip install --python .venv/bin/python --index-url https://mirrors.aliyun.com/pypi/simple/ ...`
