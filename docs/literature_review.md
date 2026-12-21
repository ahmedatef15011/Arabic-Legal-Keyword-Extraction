# Literature Review

A literature review summarizes what earlier work did on the same problem, what worked, and what gap is still open, so the project's choices are justified by evidence. Twelve papers in four groups. Every citation below was checked online (links included).

## 1. Arabic legal datasets and models

| # | Paper | What it did | What we take from it |
|---|---|---|---|
| 1 | Zarbah, Wali & Alahmadi (2026). *Legal case documents: A comprehensive dataset for Arabic NLP research and applications.* Data in Brief. [doi:10.1016/j.dib.2025.112429](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC12860909/) | **ALCD**: 3,170 Saudi Board of Grievances cases, 47 categories; each has a summary, full text, keywords and a category. | Our editor-labelled data. Its keywords are written by editors, not copied from the text, so the task is *assignment* rather than *extraction*. |
| 2 | Sayed, Aboutabl & Ghoneim (2025). *Bridging the Gap in Arabic Legal NLP: A Novel Large-Scale Corpus and Benchmark for Domain-Adapted Summarisation & Classification.* Data (MDPI). [doi:10.3390/data11070154](https://www.citedrive.com/en/discovery/bridging-the-gap-in-arabic-legal-nlp-a-novel-large-scale-corpus-and-benchmark-for-domain-adapted-summarisation-classification/) | 9,699 cases from the same court (Board of Grievances) with facts, reasons, summary and category; benchmarks summarization and classification. | Our extra data. Same court and writing style as ALCD, which makes merging valid, but it has **no keyphrases**, so we must label it (group 4). |
| 3 | Al-Qurishi, AlQaseemi & Souissi (2022). *AraLegal-BERT: A pretrained language model for Arabic legal text.* NLLP Workshop. [ACL Anthology](https://aclanthology.org/2022.nllp-1.31) | BERT pretrained on Arabic legal text; beats general Arabic BERTs on legal tasks, including a keyword task built on ~8K legal documents. | Shows that fine-tuned BERT works for Arabic legal keywords; that a legal-domain model helps is a candidate for future work. |

## 2. Keyphrase methods

| # | Paper | What it did | What we take from it |
|---|---|---|---|
| 4 | Meng et al. (2017). *Deep Keyphrase Generation.* ACL. [arXiv:1704.06879](https://arxiv.org/abs/1704.06879) | Showed 32–58% of human keyphrases are **absent** from the text, so extraction can never find them; proposed seq2seq generation (CopyRNN). | Explains why our old TF-IDF extraction scored ~1%: ~90% of ALCD keyphrases are absent. We must assign or generate them. |
| 5 | Chalkidis et al. (2019). *Large-Scale Multi-Label Text Classification on EU Legislation.* ACL. [aclanthology.org/P19-1636](https://aclanthology.org/P19-1636/) | EURLEX57K: legal documents tagged with descriptors from a controlled vocabulary (EuroVoc); fine-tuned BERT was the best model. | The closest design to ours: legal text, editor-assigned descriptors, solved as multi-label classification with BERT. |
| 6 | Helmy et al. (2018). *Applying Deep Learning for Arabic Keyphrase Extraction.* ACLing / Procedia CS. [core.ac.uk PDF](https://core.ac.uk/download/201655336.pdf) | Arabic keyphrase dataset (~6,000 abstracts) and a deep-learning extractor. | Prior Arabic keyphrase work is extraction on scientific text; legal assignment is a gap. |
| 7 | Alharbi & Al-Muhtasab (2022). *Arabic Keyphrase Extraction: Enhancing Deep Learning Models with Pre-trained Contextual Embedding and External Features.* WANLP. [aclanthology.org/2022.wanlp-1.30](https://aclanthology.org/2022.wanlp-1.30) | BiLSTM sequence labelling with BERT embeddings; F1 0.45 on ArabicKPE. | An RNN reference point and a realistic score range for Arabic keyphrases. |

## 3. Arabic transformers

| # | Paper | What it did | What we take from it |
|---|---|---|---|
| 8 | Antoun, Baly & Hajj (2020). *AraBERT: Transformer-based Model for Arabic Language Understanding.* OSACT/LREC. [aclanthology.org/2020.osact-1.2](https://aclanthology.org/2020.osact-1.2) | BERT pretrained on large Arabic corpora with Arabic-specific preprocessing; state of the art on several Arabic tasks. | **Our main model** (`aubmindlab/bert-base-arabertv02`), fine-tuned as a multi-label classifier. |
| 9 | Nagoudi, Elmadany & Abdul-Mageed (2022). *AraT5: Text-to-Text Transformers for Arabic Language Generation.* ACL. [aclanthology.org/2022.acl-long.47](https://aclanthology.org/2022.acl-long.47) | Arabic T5 models; beat mT5 on 52 of 59 generation test sets. | Planned extension: *generate* keyphrases (handles keyphrases outside the fixed vocabulary, like paper 4). |

## 4. LLM annotation and augmentation

| # | Paper | What it did | What we take from it |
|---|---|---|---|
| 10 | Wang et al. (2021). *Want To Reduce Labeling Cost? GPT-3 Can Help.* Findings of EMNLP. [aclanthology.org/2021.findings-emnlp.354](https://aclanthology.org/2021.findings-emnlp.354) | On the tasks they studied, GPT-3 reduced labeling costs by 50–96% at comparable downstream performance. Combining human and GPT-3 labels improved performance further. | Motivated testing Editor + LLM labels against Editor labels. We did not measure costs for Arabic legal cases. |
| 11 | Gilardi, Alizadeh & Kubli (2023). *ChatGPT outperforms crowd workers for text-annotation tasks.* PNAS. [doi:10.1073/pnas.2305016120](https://pmc.ncbi.nlm.nih.gov/articles/PMC10372638) | ChatGPT annotations beat crowd workers on accuracy and agreement, at ~30× lower cost. | Supports LLM annotation, but performance varies by task, so we **validate** the LLM against human labels before using it. |
| 12 | Dai et al. (2023). *AugGPT: Leveraging ChatGPT for Text Data Augmentation.* [arXiv:2302.13007](https://arxiv.org/abs/2302.13007) | Paraphrases training sentences with ChatGPT; beats older augmentation methods on few-shot classification. | Justifies the **paraphrases** variant: one LLM paraphrase per training case, train split only. |

## Gap and how this project fills it

- Arabic keyphrase work (papers 6–7) only does **extraction** on scientific abstracts. Legal keyphrases are mostly absent from the text (papers 1 and 4), so extraction cannot work.
- Multi-label assignment with BERT works for legal descriptors in English (paper 5), but has not been tested on Arabic legal keyphrases (ALCD only came out in 2026).
- Only ~3K Arabic cases have human keyphrases. LLM labelling and paraphrasing (papers 10–12) can scale the data, but their value for Arabic legal text is untested.

**This project:** fine-tune AraBERT for multi-label keyphrase assignment on ALCD, enlarged with same-court BoG cases labelled by an LLM (checked against human labels) and LLM paraphrases. Every model is tested on held-out human labels, comparing three training sets (Editor labels, Editor + LLM labels, Editor + LLM labels + paraphrases).

## What our results say about this literature

| Claim from the literature | Our result (AraBERT, ALCD test set) |
|---|---|
| Most human keyphrases are absent from the text (paper 4) | ~90% absent in ALCD, so we assign instead of extract. |
| Multi-label BERT works for legal descriptors (paper 5) | Works for Arabic too: F1@5 38.1 exact, P@3 52.7. |
| LLM labels can replace part of the human labelling (papers 10, 11) | Confirmed: adding 7,385 GLM-5-labelled cases raised F1@5 from 36.5 to 38.1, and the model beat the LLM itself (35.4). |
| LLM paraphrasing improves classifiers (paper 12) | **Not confirmed** here: F1@5 fell to 36.2. AugGPT tested few-shot sentence classification; with a keyphrase vocabulary built from counts, duplicated cases inflate the vocabulary with rare labels. |
| Generation handles absent keyphrases (papers 4, 9) | Still needed: even with the LLM-labelled cases, 46% of test keyphrases are outside the vocabulary. Future work: AraT5. |
