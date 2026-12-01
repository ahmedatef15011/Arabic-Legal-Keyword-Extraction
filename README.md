# Arabic Legal Keyword Extraction

Phase 1 preparation for **Tuesday, 1 December 2026, during the break at Dr Walaa's office**. The evaluation is mandatory, lasts five minutes, and contributes 25% of the project grade.

## Start here

Open `notebooks/01_phase1_exploration.ipynb` in VS Code with the Python and Jupyter extensions. Select the project `.venv/bin/python` as the notebook kernel and choose **Run All**. The notebook includes dataset exploration, quality flags, preprocessing examples, charts, literature review, pipeline design, and validation results. It calls the existing `src/` modules and regenerates local outputs without copying the implementation. Saved cell outputs allow review before rerunning.

Open `reports/presentation/Arabic_Legal_Keyword_Extraction.pptx` in PowerPoint for the Phase 1 presentation. The presentation and local analysis outputs are excluded from Git.

`reports/` holds the notebook’s generated charts (`figures/`), dataset and validation results (`statistics.json`), and sample predictions (`examples.json`). Running `python -m src.phase1` with the project environment recreates those outputs. The PowerPoint is a separate deliverable and the analysis command does not recreate it.

## Reproduce locally

The lock file records the tested macOS environment with Python 3.10. For another platform or Python version, install from `requirements.txt` to resolve compatible versions.

```sh
python3 -m venv .venv
.venv/bin/pip install -r requirements-lock.txt
```

The downloaded workbook belongs at `data/raw/preprocessed_categorised_data.xlsx`. Download it from [ALCD on Kaggle](https://www.kaggle.com/datasets/sohaasiri/arabic-lega-case-dataset), or use:

```sh
curl -L --fail -o /tmp/alcd.zip 'https://www.kaggle.com/api/v1/datasets/download/sohaasiri/arabic-lega-case-dataset'
unzip /tmp/alcd.zip -d data/raw
```

With the workbook in place, run the analysis and checks from the project root.

```sh
.venv/bin/python -m src.phase1
.venv/bin/python -m unittest discover -s tests -v
```

`src/phase1.py` prepares and splits the cases. `src/preprocess.py` defines the Arabic text rules, `src/evaluation.py` scores Lab 6 TF-IDF and plain frequency ranking on the validation set, and `src/plots.py` generates the figures.

The repository tracks the workbook and `splits.csv`. `reports/statistics.json` records the source SHA-256, package versions, and both methods' validation metrics (`dev_macro_exact_match` with `"tfidf"` and `"frequency"`, plus `summary_headings_removed`, `dev_gold_total`, `dev_gold_rankable`, and `dev_gold_found_in_top_10`). `reports/examples.json` records sample predictions (`predicted` for TF-IDF and `predicted_frequency` for frequency). `data/processed/splits.csv` records source Excel row numbers and fixed train/dev/test membership. The stored label `dev` and statistics keys beginning with `dev_` refer to the validation set. The test set is reserved and remains unscored; only validation results are reported.

## Scope and methodology

Input: a case summary. Output: the top 5 or 10 one- or two-word Arabic candidate phrases seen in training, ranked primarily by course (Lab 6) TF-IDF alongside a plain summary-frequency comparison (`count` in the summary), with alphabetical tie-breaking. `src/evaluation.py` computes TF-IDF directly (`TF = count / L_d`, where `L_d` is the number of candidates in the summary, and `IDF = log10(N / df)`, where `N` is the number of training summaries and `df` is the number of training summaries containing the candidate) with no smoothing and no L2 normalization; dividing by `L_d` does not change ranking inside a single summary. `scikit-learn` is used only for the random split. The source `الموضوعات` field supplies reference subject phrases, not token-level annotations. It is never used to build the training vocabulary or document frequencies. Category columns are used only for exploration.

The downloaded file is already named **preprocessed_categorised_data.xlsx**. We explore the distributed version, not original court PDFs; do not describe this work as original legal data collection. Preserve the source unchanged. The dataset paper describes Saudi Board of Grievances cases, so generalization to other jurisdictions remains untested.

`src/preprocess.py` strips a leftover leading `"الملخص"` heading from 1,984 raw summaries before normalization and deduplication, removes diacritics and tatweel, normalizes alef variants and alif maqsura, and selects Arabic tokens (median summary length is 104 Arabic tokens; median full text is 1,248). It preserves ta marbuta and the negator `لا`. The stopword list removes `ما`, which can also express negation. A small, explicit stopword list is a starting assumption. No stemming is applied. Punctuation, numbers, and stopwords cannot create artificial adjacent phrases. Numbers are omitted from candidates, which may lose useful article references.

Blank summaries/references are excluded. After heading removal, there are 22 repeated normalized summaries, leaving 3,148 usable unique cases. The deterministic 70/15/15 random split (seed 42, via `scikit-learn`) is drawn before heading removal, and the 4 newly exposed duplicates are then dropped, leaving 2,204 train, 472 validation, and 472 test cases so every remaining case keeps its original set and inspected validation cases never move into test. Both TF-IDF and frequency rank only 1–2 word candidates seen in training summaries, and `df` and `N` are computed on training summaries only. An exploratory validation run with three-word phrases raised candidate coverage from 7.8% to 8.9% but slightly reduced TF-IDF F1@10 (0.94% to 0.89%), so we keep 1–2 words. Validation scores use normalized exact phrase matches, deduplicated reference sets, and macro precision/recall/F1. Precision divides by the number actually returned (at most K). Empty predictions score zero. There is no stemming, synonym matching, or clitic segmentation in evaluation.

## Phase 2 experiments proposed

Initial audit flags **79 full texts at Excel's 32,767-character cell limit**, suggesting possible truncation, and **nine subject fields containing `الملخص`**, suggesting possible field contamination. These are flags, not verified corruption labels. The current baseline retains these records; its scores are provisional until a manual reference audit. Across the 472 validation cases (2,990 reference phrases), 9.9% occur verbatim in normalized summaries, 7.8% enter the 1–2 word candidate pool, and 225 can be ranked after filtering to candidates seen in training. On validation macro exact match (P / R / F1), Lab 6 TF-IDF scores 0.89% / 0.84% / 0.83% at top 5 and 0.74% / 1.43% / 0.95% at top 10 (finding 35 references), while plain frequency scores 1.27% / 1.49% / 1.32% at top 5 and 1.19% / 2.90% / 1.62% at top 10 (finding 56 references). Plain frequency scores higher than TF-IDF here, likely (untested) because IDF favors rarer phrases while reference subjects are broad. Both methods remain very low—most references are absent from summaries or longer than two words, and ranking is weak—so TF-IDF is kept as the main course method without claiming it performs better or that the system works well.

Audit the reference fields; report a unigram vs. unigram+bigram comparison; test conservative stopword changes on validation data; inspect clitic/morphology mismatches and near duplicates; select settings on validation data; and run one final evaluation on the reserved test set. Full-text input, TextRank, and YAKE remain possible extensions, not implemented results.

## Literature and source provenance

- Zarbah, Wali & Alahmadi. *Legal case documents: A comprehensive dataset for Arabic natural language processing research and applications*. Data in Brief, DOI [10.1016/j.dib.2025.112429](https://doi.org/10.1016/j.dib.2025.112429). Dataset motivation, annotation fields, and domain context. Published dataset counts are distinguished from locally measured statistics. [Full text](https://pmc.ncbi.nlm.nih.gov/articles/PMC12860909/).
- Mihalcea & Tarau (2004). [TextRank: Bringing Order into Text](https://aclanthology.org/W04-3252/), EMNLP, 404–411. Graph-based ranking supplies a possible corpus-independent comparator. Arabic-specific preprocessing and suitability would need validation.
- Campos et al. (2020). [YAKE! Keyword extraction from single documents using multiple local features](https://doi.org/10.1016/j.ins.2019.09.013), Information Sciences 509, 257–289. Local statistical features provide another unsupervised comparator; multilingual claims do not establish performance on ALCD.
- [scikit-learn `train_test_split` documentation](https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.train_test_split.html) covers the 70/15/15 random split.

Source access date: 27 November 2026. Dataset download: public Kaggle API endpoint linked above. Check the current Kaggle license/terms before redistributing the workbook; no redistribution license is asserted here.
