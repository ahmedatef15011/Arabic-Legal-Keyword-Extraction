# Arabic Legal Keyword Extraction
## Phase 1 team guide

Our project asks whether we can automatically pick out words and short phrases that describe an Arabic legal case. We give the program a case summary, rank words and two-word phrases seen in training with **TF-IDF** alongside a plain **frequency** comparison, and compare the top results with the subject phrases supplied by the dataset.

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

The median summary had **104 Arabic tokens**. The median full text had **1,248**. We started with summaries because they are much shorter to process and inspect. A summary can describe an idea in different words from the reference phrase, or omit it altogether. For instance, the first summary describes acting outside the scope of authority, while its reference uses the exact phrase `تجاوز الاختصاص الوظيفي`. A reader can connect the meanings even when an exact-match scorer cannot.

Source: [ALCD workbook on Kaggle](https://www.kaggle.com/datasets/sohaasiri/arabic-lega-case-dataset).

## 2. How we cleaned the data, and why

### Case-level checks

1. **Check the workbook columns.** The pipeline verifies the expected fields so it can find the summaries and reference subjects reliably.
2. **Strip the leftover `الملخص` heading.** We remove a leading `الملخص` heading from **1,984** raw summaries before normalization and deduplication.
3. **Require a usable Arabic summary and at least one usable reference phrase.** We need a summary to make a prediction and references to score it.
4. **Deduplicate normalized summaries.** Two summaries with the same normalized word sequence could otherwise land in different sets. We keep the first eligible row for each normalized summary. After heading removal, we found **22 repeated normalized summaries** (up from 18), leaving **3,148 eligible unique summaries**.
5. **Flag suspicious fields.** We found **79 full texts at Excel’s 32,767-character cell limit** and **9 subject fields containing `الملخص`**. These are signs of possible truncation or field mixing. The baseline still retains these rows while their interpretation awaits manual review.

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

We audit the workbook, draw a repeatable 70/15/15 random split (seed 42, using `scikit-learn`) before removing the leading `الملخص` heading, and then drop the 4 newly exposed duplicates. Keeping the pre-removal split ensures every remaining case stays in its original set and inspected validation cases never enter the test set.

| Set | Cases | Purpose |
|---|---:|---|
| Training | 2,204 | Build the vocabulary and learn how many training summaries contain each candidate. |
| Validation | 472 | Compare TF-IDF and plain frequency at top 5 and top 10, and inspect errors. The saved files call this set `dev`. |
| Test | 472 | Reserved and unscored for one final evaluation after choosing settings. |

**TF-IDF** stands for *term frequency–inverse document frequency*. Think of it as two questions: how often does this phrase occur in this summary, and how widespread is it across the training summaries? A term such as `المدعي` may appear in many cases. A phrase such as `فسخ العقد` may say more about a specific case if it appears there and is less widespread. Following Lab 6, we compute TF-IDF directly (`TF = count / L_d`, where `L_d` is the number of candidates in the summary; `IDF = log10(N / df)`, where `N` is the number of training summaries and `df` is how many contain the candidate), with no smoothing and no L2 normalization. Dividing by `L_d` does not change the ranking inside one summary. As a comparison, we also rank by plain **frequency** (`count` in the summary). Both methods rank the same candidates—1–2 word phrases seen in training—and break ties alphabetically. `scikit-learn` is used only for the random split, and reference subjects and category labels never enter the ranking features.

We score exact matches after normalization. If a case has four reference phrases and two of the five returned predictions match, precision is **2/5** and recall is **2/4**. F1 combines precision and recall. We calculate the scores case by case and average them so each validation case contributes equally.

| Method | Returned phrases | Validation precision | Validation recall | Validation F1 |
|---|---|---:|---:|---:|
| TF-IDF (Lab 6) | Top 5 | 0.89% | 0.84% | 0.83% |
| TF-IDF (Lab 6) | Top 10 | 0.74% | 1.43% | 0.95% |
| Plain frequency | Top 5 | 1.27% | 1.49% | 1.32% |
| Plain frequency | Top 10 | 1.19% | 2.90% | 1.62% |

Both methods give **very low exact-match scores**. Plain frequency scores higher than TF-IDF on this validation data (finding **56** references in the top 10 versus **35** for TF-IDF); a likely, untested reason is that IDF favors rarer phrases whereas the dataset's reference subjects are broad. Out of **2,990** validation reference phrases, only **9.9%** appeared verbatim in the normalized summaries, **7.8%** entered the 1–2 word candidate pool, and **225** were rankable after filtering to phrases seen in training. Most references are absent from summaries or longer than two words, and ranking itself is weak. Trying three-word phrases in an exploratory validation run raised candidate coverage from **7.8%** to **8.9%**, but TF-IDF F1@10 fell slightly (**0.94% to 0.89%**), so we kept **1–2 words**. TF-IDF remains our main course method, without claiming it outperforms frequency or that the system works well. Next steps are to audit the reference fields, report a unigram vs. unigram+bigram comparison, inspect clitics/morphology and near duplicates, and run one final evaluation on the reserved test set.

## 4. What to say on each slide

Slides 3–8 cover the professor’s six requirements in order. These lines are prompts for speaking in your own words.

| Slide | What to explain |
|---|---|
| **1. Arabic Legal Keyword Extraction** | “We give the program an Arabic legal case summary and ask it to rank words and short phrases that describe the case.” |
| **2. Legal search** | “A researcher looking through Arabic court decisions could use tags to find related cases or see their main topics before opening them. Our Phase 1 experiment measures the keyword extraction step.” |
| **3. Dataset exploration** | “We have 3,170 cases in 47 categories. Summaries are the input, and the subjects are the references. We stripped a leftover ‘الملخص’ heading from 1,984 summaries, removed 22 repeated summaries leaving 3,148 unique cases, and flagged possible data quality issues.” |
| **4. Arabic text preprocessing** | “The slide shows how we standardize different ways of writing the same words. We keep ‘لا’, filter common terms including ‘ما’, and form two-word phrases only when both words are already neighbors.” |
| **5. Category distribution and document length** | “The chart shows the six largest categories. Contract cases are the most common. The median summary (104 tokens) is much shorter than the median full text (1,248 tokens), which is why we started with summaries.” |
| **6. Related work** | “The ALCD paper explains the dataset. TextRank uses a graph of nearby words, while YAKE uses statistical clues within a document. We used Lab 6 TF-IDF for our main course method because we can explain its ranking. The other two are possible future comparisons.” |
| **7. Pipeline design** | “We check the rows, draw the 70/15/15 split before stripping the leading ‘الملخص’ heading and dropping the 4 newly exposed duplicates (giving 2,204 train, 472 validation, and 472 test cases), then generate 1–2 word candidates seen in training, rank them with TF-IDF and plain frequency, and score on validation.” |
| **8. Proposed methodology and initial results** | “We compare Lab 6 TF-IDF with plain summary frequency on the same candidates. Both exact-match scores are very low—TF-IDF F1@10 is 0.95% and frequency is 1.62%—because only 9.9% of references appear verbatim in summaries, 7.8% enter the candidate pool, and IDF may favor rare terms over broad subject tags. Next we will audit references, report unigrams vs. unigrams+bigrams, and inspect clitics and near duplicates before one final test run.” |

## 5. Questions the TA may ask

- **What goes in and what comes out?** One Arabic case summary goes in. The prototype returns up to five or ten ranked words or two-word phrases seen in training.
- **Why use validation as well as test?** Validation lets us compare settings while keeping the test set untouched and unscored for a single final evaluation.
- **Why remove duplicates before the split—and why draw the split before heading removal?** Deduplicating prevents the same normalized summary from appearing in more than one set. Drawing the seed-42 split before stripping the leading `الملخص` heading and then dropping the 4 newly exposed duplicates keeps every remaining case in its original set, so inspected validation cases never move into test. We still need to check near duplicates and related cases.
- **Why leave out stemming?** We kept candidates readable and closer to the case wording. Different Arabic word forms and attached clitics can therefore reduce exact matches.
- **Why is the F1 so low?** Out of 2,990 validation reference phrases, only 9.9% appear verbatim in summaries, 7.8% enter our 1–2 word pool, and 225 are seen in training; longer three-word phrases raised coverage to 8.9% on validation but lowered TF-IDF F1@10 slightly (0.94% to 0.89%), so we kept 1–2 words. Also, plain frequency beat TF-IDF (1.62% vs 0.95% F1@10), likely because IDF favors rare terms while reference tags are broad.
- **Can someone use the legal search tool today?** The keyword extraction experiment runs locally. Search over a legal archive is an application we propose.
- **What did we actually implement?** Dataset checks, heading removal, preprocessing, charts, the data split, Lab 6 TF-IDF and plain frequency ranking, and a first validation evaluation. Auditing references, reporting unigrams vs. unigrams+bigrams, inspecting clitics and near duplicates, TextRank/YAKE extensions, and the one final test evaluation are future work.

## References and project files

The literature slide draws on the [ALCD dataset article](https://doi.org/10.1016/j.dib.2025.112429), [TextRank by Mihalcea and Tarau](https://aclanthology.org/W04-3252/), and [YAKE by Campos et al.](https://doi.org/10.1016/j.ins.2019.09.013). The [README](README.md) describes how to download the workbook and rerun the experiment. The notebook walks through the analysis, and the PowerPoint is the presentation copy. The PowerPoint is stored locally under `reports/presentation/`, so share it separately with teammates who only have the Git checkout.
