"""Exploratory phrase-level SemF1@5 on frozen predictions, run on Colab.

Adapted from Wu et al. (2024), https://aclanthology.org/2024.findings-acl.117/
Uses Arabic-capable encoders, not their English checkpoint. No model selection.
"""

import json
from pathlib import Path

import numpy as np
from sentence_transformers import SentenceTransformer

RESULTS = Path(__file__).resolve().parents[1] / "reports" / "results"
SYSTEMS = ("arabert", "arat5", "combined")
ENCODERS = {
    "gate": ("Omartificial-Intelligence-Space/GATE-AraBert-v1", "c412cd4d9a7f8cb1c16b519a8c47ac9e89a83083", ""),
    "e5": ("intfloat/multilingual-e5-small", "614241f622f53c4eeff9890bdc4f31cfecc418b3", "query: "),
}


def similarity(pred, refs):
    if not len(pred) or not len(refs):
        return 0., 0., 0.
    cos = np.clip(pred @ refs.T, 0, 1)
    p, r = float(cos.max(1).mean()), float(cos.max(0).mean())
    return p, r, 2 * p * r / (p + r) if p + r else 0.


def delta(diffs, indices):
    lo, hi = np.percentile(diffs[indices].mean(1), [2.5, 97.5])
    return {"mean": round(float(diffs.mean()) * 100, 3), "ci95": [round(float(x) * 100, 3) for x in (lo, hi)]}


def evaluate(rows, name, revision, prefix):
    phrases = sorted({k for row in rows for field in (*SYSTEMS, "gold") for k in row[field]})
    encoder = SentenceTransformer(name, revision=revision, device="cpu")
    vec = encoder.encode([prefix + k for k in phrases], normalize_embeddings=True, show_progress_bar=False)
    assert np.isfinite(vec).all()
    index = {k: i for i, k in enumerate(phrases)}

    def matrix(keys):
        return vec[[index[k] for k in keys]]

    n = len(rows)
    refs = [matrix(row["gold"]) for row in rows]
    missed = [matrix([k for k in row["gold"] if k not in row["arabert"] and k not in row["arat5"]]) for row in rows]
    rng = np.random.default_rng(0)
    boot = rng.integers(0, n, size=(2000, n))
    offsets = rng.choice(np.arange(1, n), 20, replace=False)
    report = {"encoder": name, "revision": revision, "prefix": prefix, "cases": n,
              "other_case_offsets": offsets.tolist(), "joint_misses": sum(map(len, missed)),
              "harm_pair_cosine": round(float(vec[index["الضرر الاحتمالي"]] @ vec[index["انتفاء الضرر"]]), 4)}
    scores = {}
    for system in SYSTEMS:
        preds = [matrix(row[system][:5]) for row in rows]
        values = np.array([similarity(p, g) for p, g in zip(preds, refs, strict=True)])
        scores[system] = values[:, 2]
        control = np.mean([similarity(p, refs[(i + off) % n])[2] for off in offsets for i, p in enumerate(preds)])
        result = dict(zip(["SemP@5", "SemR@5", "SemF1@5"], (values.mean(0) * 100).round(3).tolist()))
        result["other_case_SemF1@5"] = round(float(control) * 100, 3)
        if system != "combined":
            total = sum(similarity(p, g)[1] * len(g) for p, g in zip(preds, missed))
            result["joint_miss_mean_best_cosine"] = round(total / report["joint_misses"], 5)
        if system != "arabert":
            result["minus_arabert"] = delta(scores[system] - scores["arabert"], boot)
        report[system] = result
    return report


def main():
    rows = json.loads((RESULTS / "predictions_combined.json").read_text(encoding="utf-8"))
    assert len(rows) == len({r["id"] for r in rows}) == 467
    assert all(len(row[s]) <= 5 for row in rows for s in SYSTEMS)
    for key, config in ENCODERS.items():
        out = evaluate(rows, *config)
        (RESULTS / f"semantic_{key}.json").write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
        print(key, out, flush=True)


if __name__ == "__main__":
    main()
