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

`src/phase1.py` prepares and splits the cases. `src/preprocess.py` defines the Arabic text rules, `src/evaluation.py` fits and scores TF-IDF, and `src/plots.py` generates the figures.

Raw and processed data stay outside Git. `reports/statistics.json` records the source SHA-256 and package versions. `data/processed/splits.csv` records source Excel row numbers and fixed train/dev/test membership. The stored label `dev` and statistics keys beginning with `dev_` refer to the validation set. The test set is reserved; only validation results are reported.

## Scope and methodology

Input: a case summary. Output: the top 5 or 10 one- or two-word Arabic candidate phrases, ranked by TF-IDF. The source `الموضوعات` field supplies reference subject phrases, not token-level annotations. It is never used to fit TF-IDF. Category columns are used only for exploration.

The downloaded file is already named **preprocessed_categorised_data.xlsx**. We explore the distributed version, not original court PDFs; do not describe this work as original legal data collection. Preserve the source unchanged. The dataset paper describes Saudi Board of Grievances cases, so generalization to other jurisdictions remains untested.

`src/preprocess.py` removes diacritics and tatweel, normalizes alef variants and alif maqsura, and selects Arabic tokens. It preserves ta marbuta and the negator `لا`. The stopword list removes `ما`, which can also express negation. A small, explicit stopword list is a starting assumption. No stemming is applied. Punctuation, numbers, and stopwords cannot create artificial adjacent phrases. Numbers are omitted from candidates, which may lose useful article references.

Blank summaries/references are excluded. Identical normalized summaries are deduplicated before a deterministic 70/15/15 random split (seed 42). Exact duplicates are controlled; related cases and near duplicates still require investigation. TF-IDF vocabulary and IDF are fit on train summaries only. Validation scores use normalized exact phrase matches, deduplicated reference sets, and macro precision/recall/F1. Precision divides by the number actually returned (at most K). Empty predictions score zero. There is no stemming, synonym matching, or clitic segmentation in evaluation.

## Phase 2 experiments proposed

Initial audit flags **79 full texts at Excel's 32,767-character cell limit**, suggesting possible truncation, and **nine subject fields containing `الملخص`**, suggesting possible field contamination. These are flags, not verified corruption labels. The current baseline retains these records; its scores are provisional until a manual reference audit. Only about 9.9% of normalized validation reference phrases occur in summaries, and about 7.8% enter the current candidate pool. Top-10 validation macro F1 is approximately 0.0095. This establishes a weak starting point rather than a successful final system.

Compare frequency ranking with TF-IDF; compare unigrams with unigrams+bigrams; test conservative stopword changes on validation data; inspect clitic mismatch, phrase length, absent references, and near duplicates. Select settings on validation data and evaluate once on the reserved test set. Full-text input, TextRank, and YAKE are possible extensions, not implemented results.

## Literature and source provenance

- Zarbah, Wali & Alahmadi. *Legal case documents: A comprehensive dataset for Arabic natural language processing research and applications*. Data in Brief, DOI [10.1016/j.dib.2025.112429](https://doi.org/10.1016/j.dib.2025.112429). Dataset motivation, annotation fields, and domain context. Published dataset counts are distinguished from locally measured statistics. [Full text](https://pmc.ncbi.nlm.nih.gov/articles/PMC12860909/).
- Mihalcea & Tarau (2004). [TextRank: Bringing Order into Text](https://aclanthology.org/W04-3252/), EMNLP, 404–411. Graph-based ranking supplies a possible corpus-independent comparator. Arabic-specific preprocessing and suitability would need validation.
- Campos et al. (2020). [YAKE! Keyword extraction from single documents using multiple local features](https://doi.org/10.1016/j.ins.2019.09.013), Information Sciences 509, 257–289. Local statistical features provide another unsupervised comparator; multilingual claims do not establish performance on ALCD.
- [scikit-learn feature extraction documentation](https://scikit-learn.org/stable/modules/feature_extraction.html#tfidf-term-weighting) documents the implementation, not an empirical Arabic benchmark. Our baseline uses sublinear TF, smoothed IDF, and L2 normalization. TF = 1 + log(count); IDF = log((1 + N)/(1 + df)) + 1.

Source access date: 27 November 2026. Dataset download: public Kaggle API endpoint linked above. Check the current Kaggle license/terms before redistributing the workbook; no redistribution license is asserted here.
