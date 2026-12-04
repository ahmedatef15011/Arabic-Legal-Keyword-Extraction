"""Keyphrase evaluation against the full human reference list.

Every gold keyphrase counts, including phrases the model cannot output
(outside its label vocabulary), so the numbers are not inflated.

  exact   normalized string match
  partial token-overlap credit: a prediction matches the reference with the
          highest token F1; credit = that F1 (each reference used once)
P@k, R@k, F1@k are averaged per case (macro over cases).
"""

import numpy as np


def _token_f1(a, b):
    a, b = a.split(), b.split()
    common = len(set(a) & set(b))
    if not common:
        return 0.0
    p, r = common / len(set(a)), common / len(set(b))
    return 2 * p * r / (p + r)


def _case(pred, gold, partial):
    if not pred or not gold:
        return 0.0, 0.0, 0.0
    if partial:
        unused, hits = list(gold), 0.0
        for p in pred:
            if not unused:
                break
            scores = [_token_f1(p, g) for g in unused]
            j = int(np.argmax(scores))
            hits += scores[j]
            if scores[j] > 0:
                unused.pop(j)
    else:
        hits = len(set(pred) & set(gold))
    p, r = hits / len(pred), hits / len(gold)
    return p, r, (2 * p * r / (p + r) if p + r else 0.0)


def score(predictions, golds, ks=(3, 5), partial=False):
    out = {}
    for k in ks:
        rows = np.array([_case(list(p)[:k], list(dict.fromkeys(g)), partial) for p, g in zip(predictions, golds)])
        out.update({f"P@{k}": rows[:, 0].mean(), f"R@{k}": rows[:, 1].mean(), f"F1@{k}": rows[:, 2].mean()})
    return {k: round(float(v) * 100, 2) for k, v in out.items()}


def report(predictions, golds, vocab=None):
    res = {"exact": score(predictions, golds), "partial": score(predictions, golds, partial=True)}
    if vocab is not None:
        v = set(vocab)
        total = sum(len(set(g)) for g in golds)
        res["gold_in_vocab_pct"] = round(100 * sum(len(set(g) & v) for g in golds) / total, 2)
    return res
