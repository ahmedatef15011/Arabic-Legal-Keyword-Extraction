"""Fit on training summaries and score ranked phrases on the validation set."""

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer

from .preprocess import candidates, references, tokens


def exact_scores(predicted, gold):
    """Per-case precision, recall and F1 for unique phrases."""
    matches = len(set(predicted).intersection(gold))
    precision = matches / len(predicted) if predicted else 0.0
    recall = matches / len(gold) if gold else 0.0
    f1 = 2 * precision * recall / (precision + recall) if matches else 0.0
    return precision, recall, f1


def evaluate(training_summaries, validation):
    vectorizer = TfidfVectorizer(analyzer=candidates, sublinear_tf=True, norm="l2")
    vectorizer.fit(training_summaries)
    names = vectorizer.get_feature_names_out()
    vectors = vectorizer.transform(validation["الملخص"])
    scores = {5: [], 10: []}
    examples = []
    present = eligible = total = 0

    for (index, case), vector in zip(validation.iterrows(), vectors):
        ranked = sorted(
            zip(vector.indices, vector.data),
            key=lambda item: (-item[1], names[item[0]]),
        )
        top_ten = [str(names[j]) for j, _ in ranked[:10]]
        summary = case["الملخص"]
        gold = references(case["الموضوعات"])
        for k, observations in scores.items():
            observations.append(exact_scores(top_ten[:k], gold))
        if len(examples) < 5:
            examples.append(
                dict(
                    source_excel_row=int(index) + 2,
                    summary=summary,
                    predicted=top_ten[:5],
                    reference=gold,
                )
            )
        normalized = " " + " ".join(tokens(summary)) + " "
        pool = set(candidates(summary))
        total += len(gold)
        present += sum(f" {phrase} " in normalized for phrase in gold)
        eligible += len(pool.intersection(gold))

    metrics = {
        str(k): dict(
            zip(("precision", "recall", "f1"), np.mean(observations, axis=0).tolist())
        )
        for k, observations in scores.items()
    }
    # Preserve the JSON field names used by existing notebooks and reports.
    return {
        "dev_macro_exact_match": metrics,
        "dev_gold_present_in_summary_fraction": present / total,
        "dev_gold_candidate_coverage_fraction": eligible / total,
    }, examples
