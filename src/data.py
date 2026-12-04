"""Assemble training/evaluation sets from cases.parquet plus LLM outputs.

Training variants (the data-expansion ablation):
  gold      ALCD training cases with human keyphrases only
  silver    gold + BoG cases labelled by the LLM annotator
  augmented silver + one LLM paraphrase of every training case (same labels)
Validation and test are always ALCD cases with human keyphrases.
"""

import collections
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CASES = ROOT / "data" / "processed" / "cases.parquet"
LLM = ROOT / "data" / "llm"
VARIANTS = ("gold", "silver", "augmented")


def _jsonl(name):
    path = LLM / f"{name}.jsonl"
    if not path.exists():
        return {}
    rows = [json.loads(line) for line in path.read_text().splitlines() if line.strip()]
    return {r["id"]: r for r in rows}


def load(variant="gold"):
    assert variant in VARIANTS, variant
    df = pd.read_parquet(CASES)
    df["keyphrases"] = df["keyphrases"].map(list)
    gold = df[df.source == "alcd"]
    train = gold[gold.split == "train"].copy()
    val, test = gold[gold.split == "val"].copy(), gold[gold.split == "test"].copy()

    if variant in ("silver", "augmented"):
        labels = _jsonl("label")
        bog = df[(df.source == "bog") & df.id.isin(labels)].copy()
        bog["keyphrases"] = bog.id.map(lambda i: labels[i]["keyphrases"])
        bog["label_origin"] = "llm"
        train = pd.concat([train, bog], ignore_index=True)

    if variant == "augmented":
        para = _jsonl("paraphrase")
        aug = train[train.id.isin(para)].copy()
        aug["summary"] = aug.id.map(lambda i: para[i]["paraphrase"])
        aug["id"] = aug.id + "_para"
        aug["label_origin"] = aug.label_origin + "+paraphrase"
        train = pd.concat([train, aug], ignore_index=True)

    return train.reset_index(drop=True), val.reset_index(drop=True), test.reset_index(drop=True)


def vocabulary(train, min_count=5):
    counts = collections.Counter(k for ks in train.keyphrases for k in ks)
    return sorted(k for k, n in counts.items() if n >= min_count)
