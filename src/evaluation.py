"""Rank candidates with TF-IDF or plain frequency and score the validation set."""

from collections import Counter
from math import log10

import numpy as np

from .preprocess import candidates, references, tokens


def exact_scores(predicted, gold):
    """Per-case precision, recall and F1 for unique phrases."""
    matches = len(set(predicted).intersection(gold))
    precision = matches / len(predicted) if predicted else 0.0
    recall = matches / len(gold) if gold else 0.0
    f1 = 2 * precision * recall / (precision + recall) if matches else 0.0
    return precision, recall, f1


def document_frequencies(training_summaries):
    """Number of training summaries that contain each candidate."""
    df = Counter()
    for summary in training_summaries:
        df.update(set(candidates(summary)))
    return df


def tfidf(counts, length, df, n):
    """TF = count / L_d, IDF = log10(N / df). L_d counts all candidates."""
    return {w: (c / length) * log10(n / df[w]) for w, c in counts.items()}


def top(scores, k):
    """Highest score first; ties are broken alphabetically."""
    return sorted(scores, key=lambda w: (-scores[w], w))[:k]


def evaluate(training_summaries, validation):
    df = document_frequencies(training_summaries)
    n = len(training_summaries)
    results = {m: {5: [], 10: []} for m in ("tfidf", "frequency")}
    hits = {m: 0 for m in results}
    examples = []
    present = eligible = in_vocabulary = total = 0

    for index, case in validation.iterrows():
        summary = case["الملخص"]
        pool = candidates(summary)
        # Both methods rank the same candidates: those seen in training.
        counts = Counter(w for w in pool if w in df)
        rankings = {
            "tfidf": top(tfidf(counts, len(pool), df, n), 10),
            "frequency": top(counts, 10),
        }
        gold = references(case["الموضوعات"])
        for method, ranked in rankings.items():
            hits[method] += len(set(ranked).intersection(gold))
            for k, observations in results[method].items():
                observations.append(exact_scores(ranked[:k], gold))
        if len(examples) < 5:
            examples.append(
                dict(
                    source_excel_row=int(index) + 2,
                    summary=summary,
                    predicted=rankings["tfidf"][:5],
                    predicted_frequency=rankings["frequency"][:5],
                    reference=gold,
                )
            )
        normalized = " " + " ".join(tokens(summary)) + " "
        total += len(gold)
        present += sum(f" {phrase} " in normalized for phrase in gold)
        eligible += len(set(pool).intersection(gold))
        in_vocabulary += len(set(counts).intersection(gold))

    metrics = {
        method: {
            str(k): dict(
                zip(("precision", "recall", "f1"), np.mean(obs, axis=0).tolist())
            )
            for k, obs in by_k.items()
        }
        for method, by_k in results.items()
    }
    # "dev" is the stored name of the validation set.
    return {
        "dev_macro_exact_match": metrics,
        "dev_gold_present_in_summary_fraction": present / total,
        "dev_gold_candidate_coverage_fraction": eligible / total,
        "dev_gold_total": total,
        "dev_gold_rankable": in_vocabulary,
        "dev_gold_found_in_top_10": hits,
    }, examples
