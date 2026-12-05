"""Test-set predictions and paired bootstrap confidence intervals for the AraBERT variants.

Run: python -m src.evaluate

Loads each saved model, predicts the top-10 keyphrases for every test case,
saves them to reports/results/predictions_<variant>.json, and resamples the
467 test cases 2,000 times (same resample for every model) to get 95%
confidence intervals for F1@5 and for the differences between variants.
"""

import json
from itertools import combinations
from pathlib import Path

import numpy as np
import torch
from transformers import AutoModelForSequenceClassification, AutoTokenizer

from src.data import load
from src.metrics import _case

ROOT = Path(__file__).resolve().parents[1]
MODEL = "bert-base-arabertv02"
VARIANTS = ["gold", "silver", "augmented"]
N_BOOT, SEED = 2000, 0


@torch.no_grad()
def predict(ckpt, texts, device, k=10, batch=32):
    tok = AutoTokenizer.from_pretrained(ckpt)
    model = AutoModelForSequenceClassification.from_pretrained(ckpt).to(device).eval()
    vocab = json.loads((ckpt / "vocab.json").read_text())
    out = []
    for i in range(0, len(texts), batch):
        enc = tok(texts[i:i + batch], truncation=True, max_length=256, padding=True, return_tensors="pt").to(device)
        probs = torch.sigmoid(model(**enc).logits.float())
        top = probs.topk(k, dim=1)
        for idx, p in zip(top.indices.cpu().numpy(), top.values.cpu().numpy()):
            out.append([(vocab[j], round(float(s), 4)) for j, s in zip(idx, p)])
    return out


# Some ALCD rows have fragments of the judgment text in the keyphrase column ("ه", "وتاريخ", "لعام ه ...").
LEAKED = {"في", "اثر ذلك", "اثره", "بتاريخ", "وتاريخ", "الوقائع", "بما حاصله", "المدعي", "المدعي عليها"}


def corrupted(k):
    return len(k) <= 2 or k in LEAKED or "وتاريخ" in k or k.startswith("لعام") or "رقم" in k.split()


def per_case_f1(preds, golds, partial):
    return np.array([_case([k for k, _ in p][:5], list(dict.fromkeys(g)), partial)[2] for p, g in zip(preds, golds)])


def ci(x):
    lo, hi = np.percentile(x, [2.5, 97.5])
    return [round(100 * float(lo), 2), round(100 * float(hi), 2)]


def main():
    device = "cuda" if torch.cuda.is_available() else "cpu"
    _, _, test = load("gold")
    golds = test.keyphrases.tolist()
    rng = np.random.default_rng(SEED)
    boot = rng.integers(0, len(test), size=(N_BOOT, len(test)))

    scores, result = {}, {"n_test": len(test), "n_boot": N_BOOT, "f1@5": {}, "differences": {}}
    for v in VARIANTS:
        preds = predict(ROOT / "models" / f"{MODEL}_{v}", test.summary.tolist(), device)
        (ROOT / "reports" / "results" / f"predictions_{v}.json").write_text(json.dumps(
            [{"id": i, "gold": list(g), "pred": p} for i, g, p in zip(test.id, golds, preds)],
            ensure_ascii=False, indent=1))
        for m, partial in [("exact", False), ("partial", True)]:
            s = per_case_f1(preds, golds, partial)
            scores[v, m] = s
            result["f1@5"].setdefault(v, {})[m] = {"mean": round(100 * s.mean(), 2), "ci95": ci(s[boot].mean(1))}
        print(v, result["f1@5"][v], flush=True)

    for a, b in combinations(VARIANTS, 2):
        for m in ("exact", "partial"):
            d = scores[b, m][boot].mean(1) - scores[a, m][boot].mean(1)
            result["differences"][f"{b} - {a} ({m})"] = {
                "mean": round(100 * float((scores[b, m] - scores[a, m]).mean()), 2), "ci95": ci(d),
                "share_of_resamples_above_0": round(float((d > 0).mean()), 3)}

    clean = np.array([not any(corrupted(k) for k in g) for g in golds])
    result["clean_test"] = {"n_cases": int(clean.sum()), "note": "test cases whose keyphrases contain no leaked text fragments",
                            "f1@5": {v: {m: round(100 * float(scores[v, m][clean].mean()), 2) for m in ("exact", "partial")}
                                     for v in VARIANTS}}
    print(json.dumps(result["clean_test"], indent=2))

    out = ROOT / "reports" / "results" / "bootstrap_test.json"
    out.write_text(json.dumps(result, indent=2))
    print(json.dumps(result["differences"], indent=2))


if __name__ == "__main__":
    main()
