"""Combine AraBERT (picks from a list) with AraT5 (writes phrases), and analyse the errors.

Run after src.train_arat5 and src.evaluate: python -m src.combine

Combined score of a keyphrase = AraBERT probability + w * share of AraT5 beams
that contain it. The one weight w is chosen on validation; test is only scored.
Also reports paired bootstrap intervals against AraBERT, F1 at 1..5 keyphrases,
and which reference keyphrases each system finds.
"""

import json
from collections import Counter
from pathlib import Path

import numpy as np

from src.data import load
from src.evaluate import N_BOOT, SEED, MODEL, ci, corrupted, per_case_f1, predict
from src.metrics import _case, report
from src.train_arat5 import merge, parse

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "reports" / "results"
T5 = "arat5v2_lora_silver"
WEIGHTS = [0, 0.05, 0.1, 0.15, 0.2, 0.3, 0.4, 0.5, 0.75, 1, 1.5, 2, 3, 5]


def read(name):
    return json.loads((RESULTS / name).read_text())


def fuse(bert, beams, w, k=10):
    """bert: [(keyphrase, prob)], beams: raw AraT5 outputs."""
    score = Counter(dict(bert))
    for b in beams:
        for p in parse(b):
            score[p] += w / len(beams)
    return [p for p, _ in score.most_common(k)]


def load_split(split, df):
    path = RESULTS / ("predictions_silver.json" if split == "test" else "predictions_silver_val.json")
    if not path.exists():
        preds = predict(ROOT / "models" / f"{MODEL}_silver", df.summary.tolist(), "cpu")
        path.write_text(json.dumps([{"id": i, "gold": list(g), "pred": p} for i, g, p in zip(df.id, df.keyphrases, preds)],
                                   ensure_ascii=False, indent=1))
    bert, t5 = json.loads(path.read_text()), read(f"generations_{T5}_{split}.json")
    ids = df.id.tolist()
    assert [r["id"] for r in bert] == ids and [r["id"] for r in t5] == ids
    return [r["pred"] for r in bert], [r["beams"] for r in t5]


def found(preds, golds, group_of):
    """Share of the reference keyphrases of each group that are in the top 5."""
    hit, total = Counter(), Counter()
    for p, g in zip(preds, golds):
        for pos, k in enumerate(dict.fromkeys(g)):
            grp = group_of(k, pos)
            total[grp] += 1
            hit[grp] += k in p[:5]
    return {g: {"n": total[g], "found_pct": round(100 * hit[g] / total[g], 1)} for g in sorted(total)}


def main():
    train, val, test = load("silver")
    freq = Counter(k for ks in train.keyphrases for k in set(ks))
    val_bert, val_t5 = load_split("val", val)
    test_bert, test_t5 = load_split("test", test)
    golds = test.keyphrases.tolist()

    tune = {w: report([fuse(b, t, w) for b, t in zip(val_bert, val_t5)], val.keyphrases)["exact"]["F1@5"] for w in WEIGHTS}
    w = max(tune, key=tune.get)
    single = read(f"{T5}.json")["val"]
    decode = max(single, key=lambda d: single[d]["exact"]["F1@5"])  # best beam or merged beams, by validation
    t5_list = (lambda b: parse(b[0])) if decode == "best_beam" else merge

    systems = {"arabert": [[k for k, _ in b] for b in test_bert],
               "arat5": [t5_list(b) for b in test_t5],
               "combined": [fuse(b, t, w) for b, t in zip(test_bert, test_t5)]}
    out = {"weight": w, "val_f1@5_by_weight": tune, "arat5_decoding": decode,
           "test": {s: report(p, golds) for s, p in systems.items()},
           "test_f1_exact_by_k": {s: [round(100 * float(np.mean([_case(x[:k], list(dict.fromkeys(g)), False)[2]
                                                                 for x, g in zip(p, golds)])), 2) for k in range(1, 6)]
                                  for s, p in systems.items()}}

    boot = np.random.default_rng(SEED).integers(0, len(test), size=(N_BOOT, len(test)))
    clean = np.array([not any(corrupted(k) for k in g) for g in golds])
    f1 = {(s, m): per_case_f1([[(k, 1) for k in x] for x in p], golds, m == "partial")
          for s, p in systems.items() for m in ("exact", "partial")}
    out["minus_arabert"] = {f"{s} ({m})": {"mean": round(100 * float((f1[s, m] - f1["arabert", m]).mean()), 2),
                                           "ci95": ci(f1[s, m][boot].mean(1) - f1["arabert", m][boot].mean(1))}
                            for s in ("arat5", "combined") for m in ("exact", "partial")}
    out["clean_test"] = {s: {m: round(100 * float(f1[s, m][clean].mean()), 2) for m in ("exact", "partial")} for s in systems}

    def availability(k, _):
        return "in AraBERT's list" if freq[k] >= 5 else "in training, under 5 uses" if freq[k] else "never in training"

    def frequency(k, _):
        return "100+" if freq[k] >= 100 else "20-99" if freq[k] >= 20 else "5-19" if freq[k] >= 5 else "0-4"

    out["found_in_top5"] = {name: {s: found(p, golds, fn) for s, p in systems.items()} for name, fn in
                            [("availability", availability), ("training_frequency", frequency),
                             ("position", lambda k, pos: str(min(pos, 4) + 1) + ("+" if pos >= 4 else ""))]}
    out["cases"] = {s: dict(Counter("all" if set(g) <= set(p[:5]) else "some" if set(g) & set(p[:5]) else "none"
                                    for p, g in zip(ps, golds))) for s, ps in systems.items()}
    wrong = {s: [(k, g) for p, g in zip(ps, golds) for k in p[:5] if k not in g] for s, ps in systems.items()}
    out["wrong_predictions_sharing_a_word_pct"] = {
        s: round(100 * np.mean([bool(set(k.split()) & {t for x in g for t in x.split()}) for k, g in ws]), 1) for s, ws in wrong.items()}
    new = [(k, k in g) for p, g in zip(systems["arat5"], golds) for k in p[:5] if not freq[k]]
    out["arat5_phrases_never_in_training"] = {"n": len(new), "correct": sum(c for _, c in new)}

    (RESULTS / "combined.json").write_text(json.dumps(out, ensure_ascii=False, indent=2))
    (RESULTS / "predictions_combined.json").write_text(json.dumps(
        [{"id": i, "gold": list(g), **{s: systems[s][n][:5] for s in systems}} for n, (i, g) in enumerate(zip(test.id, golds))],
        ensure_ascii=False, indent=1))
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
