"""Run from repository root: python -m src.phase1."""

from pathlib import Path
from collections import Counter
import hashlib
import json
import platform
import importlib.metadata
import pandas as pd
from .plots import plot_exploration
from .evaluation import evaluate
from sklearn.model_selection import train_test_split
from .preprocess import tokens, references, strip_heading

ROOT = Path(__file__).resolve().parents[1]


def eligible_rows(normalized_summaries, valid):
    """Keep the first eligible row for each normalized summary."""
    eligible = normalized_summaries.loc[valid]
    return eligible.index[~eligible.duplicated()]


def main():
    path = ROOT / "data/raw/preprocessed_categorised_data.xlsx"
    if not path.is_file():
        raise FileNotFoundError(
            f"Missing ALCD workbook at {path}. See the setup steps in README.md."
        )
    df = pd.read_excel(path).fillna("")
    expected = ["الموضوعات", "الملخص", "النص", "التصنيف_العربي", "Category_English"]
    if list(df.columns) != expected:
        raise ValueError(f"Unexpected schema: {list(df.columns)}")
    out = ROOT / "reports"
    figs = out / "figures"
    figs.mkdir(parents=True, exist_ok=True)
    # The split is drawn before heading removal so that cases keep their original
    # set, and validation cases already inspected never move into the test set.
    original_keys = df["الملخص"].map(lambda x: " ".join(tokens(x)))
    cleaned = df["الملخص"].map(strip_heading)
    headings_removed = int(cleaned.ne(df["الملخص"]).sum())
    duplicate_rows = int(df.duplicated().sum())
    df["الملخص"] = cleaned
    lengths = {c: df[c].map(lambda x: len(tokens(x))) for c in ["الملخص", "النص"]}
    keys = df["الملخص"].map(lambda x: " ".join(tokens(x)))
    has_references = df["الموضوعات"].map(lambda x: bool(references(x)))
    valid = keys.ne("") & has_references
    usable = df.loc[eligible_rows(keys, valid)].copy()
    drawn = eligible_rows(original_keys, original_keys.ne("") & has_references)
    train, rest = train_test_split(
        drawn.to_numpy(), test_size=0.3, random_state=42
    )
    validation, test = train_test_split(rest, test_size=0.5, random_state=42)
    split = {
        int(i): name
        for name, idx in [("train", train), ("dev", validation), ("test", test)]
        for i in idx
        if i in usable.index
    }
    train = [i for i in split if split[i] == "train"]
    validation = [i for i in split if split[i] == "dev"]
    validation_stats, examples = evaluate(df.loc[train, "الملخص"], df.loc[validation])
    stats = {
        "rows": len(df),
        "columns": expected,
        "blank_cells": {
            c: int(df[c].astype(str).str.strip().eq("").sum()) for c in expected
        },
        "exact_duplicate_rows": duplicate_rows,
        "summary_headings_removed": headings_removed,
        "duplicate_normalized_summaries": int(keys.duplicated().sum()),
        "usable_unique_summaries": len(usable),
        "categories": int(df.Category_English.nunique()),
        "full_texts_at_excel_character_limit": int(
            df["النص"].str.len().eq(32767).sum()
        ),
        "reference_fields_containing_summary_marker": int(
            df["الموضوعات"].str.contains("الملخص").sum()
        ),
        "lengths_arabic_tokens": {
            c: s.describe(percentiles=[0.5, 0.9, 0.95]).to_dict()
            for c, s in lengths.items()
        },
        "split_counts": dict(Counter(split.values())),
        "seed": 42,
        **validation_stats,
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "versions": {
            p: importlib.metadata.version(p)
            for p in ["pandas", "scikit-learn", "matplotlib", "openpyxl"]
        },
        "python": platform.python_version(),
    }
    (out / "statistics.json").write_text(
        json.dumps(stats, ensure_ascii=False, indent=2)
    )
    (out / "examples.json").write_text(
        json.dumps(examples, ensure_ascii=False, indent=2)
    )
    (ROOT / "data/processed").mkdir(parents=True, exist_ok=True)
    pd.DataFrame(
        [{"source_excel_row": i + 2, "split": s} for i, s in sorted(split.items())]
    ).to_csv(ROOT / "data/processed/splits.csv", index=False)
    usable.assign(
        source_excel_row=usable.index + 2,
        split=[split[i] for i in usable.index],
        normalized_summary=usable["الملخص"].map(lambda x: " ".join(tokens(x))),
    ).to_json(
        ROOT / "data/processed/cases.jsonl",
        orient="records",
        lines=True,
        force_ascii=False,
    )
    plot_exploration(df, lengths, figs)
    print(json.dumps(stats, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
