"""Count exact top-five hits by training frequency from saved predictions."""

import json
from collections import Counter
from pathlib import Path

from src.data import load

RESULTS = Path(__file__).resolve().parents[1] / "reports" / "results"


def main():
    train, _, test = load("silver")
    freq = Counter(k for keys in train.keyphrases for k in set(keys))
    rows = json.loads((RESULTS / "predictions_combined.json").read_text(encoding="utf-8"))
    assert [r["id"] for r in rows] == test.id.tolist()
    out = {}
    for system in ("arabert", "arat5", "combined"):
        hits = [(r["id"], k) for r in rows for k in r[system][:5] if k in r["gold"]]
        out[system] = {
            "in_list": sum(freq[k] >= 5 for _, k in hits),
            "rare": sum(0 < freq[k] < 5 for _, k in hits),
            "unseen": [{"id": i, "phrase": k} for i, k in hits if not freq[k]],
            "returned": sum(len(r[system][:5]) for r in rows),
            "short_lists": sum(len(r[system]) < 5 for r in rows),
        }
    (RESULTS / "coverage_hits.json").write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
