# Arabic Legal Keyword Extraction
## Phase 1 team guide

Our project asks whether we can automatically pick out words and short phrases that describe an Arabic legal case. We give the program a case summary, rank words and two-word phrases with **TF-IDF**, and compare its top results with the subject phrases supplied by the dataset.

A practical use is **searching an archive of Arabic court decisions**. A researcher looking for employment disputes could browse cases tagged with phrases such as **عقد العمل** (employment contract) and **تعويض** (compensation). The slides also use **إنهاء عقد العمل** (termination of an employment contract) to illustrate a possible archive tag. That example has three words, so it is outside the current baseline’s candidate limit. Phase 1 covers data exploration, preprocessing, pipeline design, and an initial validation experiment. A searchable archive would need its own implementation and evaluation.

[Open the PowerPoint](reports/presentation/Arabic_Legal_Keyword_Extraction.pptx) · [Open the exploration notebook](notebooks/01_phase1_exploration.ipynb)

## 1. The dataset and its five columns

ALCD is the **Arabic Legal Case Dataset**. Our workbook contains **3,170 Saudi legal cases** and **47 categories**. Each row represents one case. The same row contains the full text, the summary, several reference subject phrases, and a broad category with Arabic and English labels.

The first case in the workbook concerns a police officer who ordered a workshop closed after a complaint from his brother. The summary says that the action exceeded his official authority.

| Workbook column | Example from the first case | How we use it |
|---|---|---|
| `النص` | Begins «الوقائع أقامت هيئة الرقابة والتحقيق بمنطقة جازان هذه الدعوى الجزائية…» | Contains the detailed case. We inspect its length in the dataset analysis. |
| `الملخص` | The shorter account says the officer ordered the workshop closed based on his brother’s complaint and that the action exceeded his authority. | **Model input.** The extractor looks for candidate phrases in this text. |
| `الموضوعات` | `إساءة استعمال السلطة` (abuse of power), `رجل أمن` (security officer), `تجاوز الاختصاص الوظيفي` (exceeding official authority). | **Evaluation references.** We check which predicted phrases match these. |
| `التصنيف_العربي` | `إساءة استعمال السلطة` | One broad Arabic category. We use category labels to explore how cases are distributed. |
| `Category_English` | `Abuse of Power` | English label for the same category, used in the category chart. |

The first subject phrase happens to match the category label in this row. The category is one broad label for filing the case. The subjects are a list of more specific phrases that can describe who was involved or what issue arose.

The median summary had **105 Arabic tokens**. The median full text had **1,248**. We started with summaries because they are much shorter to process and inspect. A summary can describe an idea in different words from the reference phrase, or omit it altogether. For instance, the first summary describes acting outside the scope of authority, while its reference uses the exact phrase `تجاوز الاختصاص الوظيفي`. A reader can connect the meanings even when an exact-match scorer cannot.

Source: [ALCD workbook on Kaggle](https://www.kaggle.com/datasets/sohaasiri/arabic-lega-case-dataset).

## 2. How we cleaned the data, and why

### Case-level checks

1. **Check the workbook columns.** The pipeline verifies the expected fields so it can find the summaries and reference subjects reliably.
2. **Require a usable Arabic summary and at least one usable reference phrase.** We need a summary to make a prediction and references to score it.
3. **Deduplicate normalized summaries before splitting.** Two summaries with the same normalized word sequence could otherwise land in different sets. We keep the first eligible row for each normalized summary. We found **18 repeated normalized summaries**, leaving **3,152 eligible unique summaries**.
4. **Flag suspicious fields.** We found **79 full texts at Excel’s 32,767-character cell limit** and **9 subject fields containing `الملخص`**. These are signs of possible truncation or field mixing. The baseline retained these rows while their interpretation awaits manual review.

### Arabic text and phrase candidates

| Decision | Reason and tradeoff |
|---|---|
| Standardize Unicode forms and remove diacritics and tatweel (`ـ`). | Different digital forms, vowel marks, and decorative stretching can split occurrences of a term across multiple spellings. Removing marks makes comparison easier but can erase distinctions. |
| Map alef variants (`أ`, `إ`, `آ`, `ٱ`) to `ا` and `ى` to `ي`. | This reduces spelling variation. It can also merge distinct forms, such as `على` and `علي`. |
| Split on characters outside the Arabic letter range and whitespace. | Punctuation and numbers act as boundaries, so a two-word candidate cannot cross a comma. Numeric identifiers are excluded, which limits phrases such as `المادة ٨٠`. |
| Filter a small list of common words and skip single-letter candidates. | Words such as `في` and `من` are rarely useful as tags on their own. We keep `لا`, but the current list removes `ما`, which can also express negation. |
| Form candidates from single words and adjacent word pairs. | This allows terms such as `تعويض` and `عقد العمل`. Adjacency is checked before filtering, so deleting `في` from `عقد في العمل` cannot create a new pair. The two-word limit excludes longer reference phrases. |
| Keep `ة` and leave inflection and attached particles alone. | The phrases stay close to their original wording. Forms such as `العقد` and `والعقد` can still count as different tokens. |

**Example for the TA.** In `إِلْغَاء عَقْد العَمَل، لا تعويضَ في المادّة ٨٠.`, the cleaning turns `إِلْغَاء` into `الغاء`. The words `عقد العمل` form a candidate because they are already next to each other. The comma stops a pair from crossing between clauses. We keep `لا`, filter `في`, and exclude `٨٠`.

**Reference phrases.** We split the subject field on separators such as spaced dashes and semicolons, apply the same spelling normalization, and remove empty and duplicate phrases. The reference list keeps its stopwords and longer phrases. This lets us measure where our candidate rules are too restrictive.

## 3. Pipeline, method, and results

We audit the workbook, select usable unique summaries, and make a repeatable random split with seed 42.

| Set | Cases | Purpose |
|---|---:|---|
| Training | 2,206 | Build the vocabulary and learn how common each candidate is across summaries. |
| Validation | 473 | Compare the top-five and top-ten settings and inspect errors. The saved files call this set `dev`. |
| Test | 473 | Reserve for a final evaluation after choosing the settings. |

**TF-IDF** stands for *term frequency–inverse document frequency*. Think of it as two questions: how often does this phrase occur in this summary, and how widespread is it across the training summaries? A term such as `المدعي` may appear in many cases. A phrase such as `فسخ العقد` may say more about a specific case if it appears there and is less widespread. TF-IDF uses both signals to rank candidates. The references and category labels never enter the ranking features.

We score exact matches after normalization. If a case has four reference phrases and two of the five returned predictions match, precision is **2/5** and recall is **2/4**. F1 combines precision and recall. We calculate the scores case by case and average them so each validation case contributes equally.

| Returned phrases | Validation precision | Validation recall | Validation F1 |
|---|---:|---:|---:|
| Top 5 | 0.93% | 0.88% | 0.87% |
| Top 10 | 0.74% | 1.44% | 0.95% |

These are **low preliminary exact-match scores**. Returning ten phrases recovered more references on average, and a smaller share of the returned phrases matched. Only **9.9% of validation reference phrases appeared word for word** in the normalized summaries, and **7.8%** were in the current candidate pool before applying TF-IDF’s training vocabulary. Phrase length, missing wording, spelling and morphology, reference quality, and the ranking itself can all contribute to missed matches. Next steps are to audit the reference fields, compare against simple frequency ranking, and tune candidate extraction on validation data before using the test set.

## 4. What to say on each slide

Slides 3–8 cover the professor’s six requirements in order. These lines are prompts for speaking in your own words.

| Slide | What to explain |
|---|---|
| **1. Arabic Legal Keyword Extraction** | “We give the program an Arabic legal case summary and ask it to rank words and short phrases that describe the case.” |
| **2. Legal search** | “A researcher looking through Arabic court decisions could use tags to find related cases or see their main topics before opening them. Our Phase 1 experiment measures the keyword extraction step.” |
| **3. Dataset exploration** | “We have 3,170 cases in 47 categories. Summaries are the input, and the subjects are the references. We removed repeated summaries and flagged possible data quality issues.” |
| **4. Arabic text preprocessing** | “The slide shows how we standardize different ways of writing the same words. We filter common terms and form two-word phrases only when both words are already neighbors.” |
| **5. Category distribution and document length** | “The chart shows the six largest categories. Contract cases are the most common. The median summary is much shorter than the median full text, which is why we started with summaries.” |
| **6. Related work** | “The ALCD paper explains the dataset. TextRank uses a graph of nearby words, while YAKE uses statistical clues within a document. We used TF-IDF for the first experiment because we can explain its ranking. The other two are possible future comparisons.” |
| **7. Pipeline design** | “We check the rows and remove repeated summaries, split into training, validation, and test, then generate and rank candidates. We learn TF-IDF weights from training summaries and report initial scores on validation.” |
| **8. Proposed methodology and initial results** | “TF-IDF combines how often a phrase appears here with how widespread it is across training cases. Exact-match scores were low. Many references do not appear verbatim in the summaries, and some are outside the candidate rules. We’ll audit references and compare frequency ranking before the final test.” |

## 5. Questions the TA may ask

- **What goes in and what comes out?** One Arabic case summary goes in. The prototype returns up to five or ten ranked words or two-word phrases.
- **Why use validation as well as test?** Validation lets us compare settings while keeping the test cases available for a final evaluation.
- **Why remove duplicates before the split?** It prevents the same normalized summary from appearing in more than one set. We still need to check near duplicates and related cases.
- **Why leave out stemming?** We kept candidates readable and closer to the case wording. Different Arabic word forms can therefore reduce exact matches.
- **Why is the F1 so low?** Many reference phrases are absent from the summaries or too long for the candidate generator. A phrase can also be useful and still miss an exact match. The current results point to what we should investigate next.
- **Can someone use the legal search tool today?** The keyword extraction experiment runs locally. Search over a legal archive is an application we propose.
- **What did we actually implement?** Dataset checks, preprocessing, charts, the data split, TF-IDF ranking, and a first validation evaluation. Final test evaluation and the other ranking methods are future work.

## References and project files

The literature slide draws on the [ALCD dataset article](https://doi.org/10.1016/j.dib.2025.112429), [TextRank by Mihalcea and Tarau](https://aclanthology.org/W04-3252/), and [YAKE by Campos et al.](https://doi.org/10.1016/j.ins.2019.09.013). The [README](README.md) describes how to download the workbook and rerun the experiment. The notebook walks through the analysis, and the PowerPoint is the presentation copy. The PowerPoint is stored locally under `reports/presentation/`, so share it separately with teammates who only have the Git checkout.
