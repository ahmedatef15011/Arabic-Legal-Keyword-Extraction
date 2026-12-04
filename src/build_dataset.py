"""Merge ALCD and the Board of Grievances (BoG) corpus into one clean case table.

Run: python -m src.build_dataset
Writes data/processed/cases.parquet and reports/data_stats.json.

Pipeline
1. Load both workbooks and map them to one schema.
2. Clean text, strip the leftover "الملخص" heading, drop rows with a summary
   shorter than MIN_TOKENS Arabic words.
3. Drop exact duplicates (same normalized summary), preferring ALCD rows
   because they carry human keyphrases.
4. Drop BoG rows that are near-duplicates (TF-IDF cosine >= NEAR_DUP) of an
   ALCD case: they are the same court decision published twice. The match is
   recorded so the BoG sub-class can be attached to the ALCD row.
5. Group remaining near-duplicates inside each source and split ALCD (gold
   labels) 70/15/15 by group. Validation and test contain ALCD only.
6. All BoG rows go to train, except rows similar (>= LEAK) to any ALCD
   validation/test case, which are removed to prevent leakage.
"""

import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.sparse.csgraph import connected_components
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.model_selection import GroupShuffleSplit
from sklearn.neighbors import NearestNeighbors

from src.text import clean, keyphrases, normalize, strip_heading, tokens

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "processed" / "cases.parquet"
STATS = ROOT / "reports" / "data_stats.json"
SEED = 42
MIN_TOKENS = 15
NEAR_DUP = 0.90
LEAK = 0.80
EXCEL_CELL_LIMIT = 32767


def load_alcd():
    df = pd.read_excel(RAW / "alcd.xlsx")
    return pd.DataFrame({
        "id": [f"alcd_{i + 2}" for i in df.index],  # Excel row number
        "source": "alcd",
        "summary": df["الملخص"].map(lambda s: clean(strip_heading(s)) if isinstance(s, str) else ""),
        "text": df["النص"].fillna("").map(clean),
        "keyphrases": df["الموضوعات"].map(keyphrases),
        "label_origin": "human",
        "category": df["التصنيف_العربي"].fillna("").map(clean),
        "category_en": df["Category_English"].fillna(""),
        "super_class": "",
        "sub_class": "",
        "text_truncated": df["النص"].astype(str).str.len() >= EXCEL_CELL_LIMIT,
    })


def load_bog():
    df = pd.read_excel(RAW / "bog.xlsx")
    text = df["facts"].fillna("").astype(str) + "\n" + df["reason"].fillna("").astype(str)
    return pd.DataFrame({
        "id": [f"bog_{i + 2}" for i in df.index],
        "source": "bog",
        "summary": df["summary"].map(lambda s: clean(strip_heading(s)) if isinstance(s, str) else ""),
        "text": text.map(clean),
        "keyphrases": [[] for _ in df.index],
        "label_origin": "",
        "category": "",
        "category_en": "",
        "super_class": df["super_class"].fillna("").map(clean),
        "sub_class": df["sub_class_clean"].fillna("").map(clean),
        "text_truncated": (df["facts"].astype(str).str.len() >= EXCEL_CELL_LIMIT)
        | (df["reason"].astype(str).str.len() >= EXCEL_CELL_LIMIT),
    })


def vectors(summaries):
    norm = summaries.map(lambda s: " ".join(tokens(s)))
    return TfidfVectorizer(ngram_range=(1, 2), min_df=2, sublinear_tf=True).fit_transform(norm)


def neighbours(X_query, X_ref, k=10):
    nn = NearestNeighbors(n_neighbors=min(k, X_ref.shape[0]), metric="cosine").fit(X_ref)
    dist, idx = nn.kneighbors(X_query)
    return 1 - dist, idx


def main():
    stats = {"sha256": {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(RAW.glob("*.xlsx"))}}
    alcd, bog = load_alcd(), load_bog()
    stats["raw_rows"] = {"alcd": len(alcd), "bog": len(bog)}
    df = pd.concat([alcd, bog], ignore_index=True)

    # 2. Usable rows.
    df["n_tokens"] = df["summary"].map(lambda s: len(tokens(s)))
    short = df["n_tokens"] < MIN_TOKENS
    no_labels = (df["source"] == "alcd") & (df["keyphrases"].str.len() == 0)
    stats["dropped_short_summary"] = df[short].groupby("source").size().to_dict()
    stats["dropped_alcd_no_keyphrases"] = int((no_labels & ~short).sum())
    df = df[~short & ~no_labels].reset_index(drop=True)

    # 3. Exact duplicates (ALCD rows come first, so they are kept).
    key = df["summary"].map(lambda s: " ".join(tokens(s)))
    dup = key.duplicated()
    stats["dropped_exact_duplicates"] = df[dup].groupby("source").size().to_dict()
    df = df[~dup].reset_index(drop=True)

    # 4. Cross-source near duplicates.
    X = vectors(df["summary"])
    is_alcd = (df["source"] == "alcd").to_numpy()
    a_idx, b_idx = np.where(is_alcd)[0], np.where(~is_alcd)[0]
    sim, nb = neighbours(X[b_idx], X[a_idx], k=1)
    cross = sim[:, 0] >= NEAR_DUP
    for b, a in zip(b_idx[cross], a_idx[nb[cross, 0]]):
        if not df.at[a, "sub_class"]:
            df.at[a, "super_class"] = df.at[b, "super_class"]
            df.at[a, "sub_class"] = df.at[b, "sub_class"]
    stats["dropped_bog_near_duplicates_of_alcd"] = int(cross.sum())
    keep = np.ones(len(df), bool)
    keep[b_idx[cross]] = False
    df, X = df[keep].reset_index(drop=True), X[keep]

    # 5. Near-duplicate groups (connected components over similar pairs).
    sim, nb = neighbours(X, X)
    rows = np.repeat(np.arange(len(df)), nb.shape[1])
    mask = (sim.ravel() >= NEAR_DUP) & (rows != nb.ravel())
    from scipy.sparse import coo_matrix
    graph = coo_matrix((np.ones(mask.sum()), (rows[mask], nb.ravel()[mask])), shape=(len(df), len(df)))
    _, groups = connected_components(graph, directed=False)
    df["group"] = groups
    stats["near_duplicate_groups_size_gt1"] = int((pd.Series(groups).value_counts() > 1).sum())

    alcd_rows = df.index[df["source"] == "alcd"]
    g = df.loc[alcd_rows, "group"]
    train_i, rest_i = next(GroupShuffleSplit(1, test_size=0.30, random_state=SEED).split(alcd_rows, groups=g))
    rest = alcd_rows[rest_i]
    val_i, test_i = next(GroupShuffleSplit(1, test_size=0.50, random_state=SEED).split(rest, groups=g[rest]))
    df["split"] = "train"
    df.loc[rest[val_i], "split"] = "val"
    df.loc[rest[test_i], "split"] = "test"

    # 6. Leakage guard: BoG rows too close to any evaluation case.
    held = df.index[df["split"] != "train"]
    bog_rows = df.index[df["source"] == "bog"]
    sim, _ = neighbours(X[bog_rows], X[held], k=1)
    held_groups = set(df.loc[held, "group"])
    leak = (sim[:, 0] >= LEAK) | df.loc[bog_rows, "group"].isin(held_groups).to_numpy()
    stats["dropped_bog_leakage"] = int(leak.sum())
    df = df.drop(index=bog_rows[leak]).reset_index(drop=True)

    df["text_chars"] = df["text"].str.len()
    stats["final"] = {
        "rows": len(df),
        "by_source": df.groupby("source").size().to_dict(),
        "by_split_source": df.groupby(["split", "source"]).size().unstack(fill_value=0).to_dict("index"),
        "summary_tokens_median": float(df["n_tokens"].median()),
        "text_truncated_flags": df.groupby("source")["text_truncated"].sum().astype(int).to_dict(),
        "alcd_with_bog_sub_class": int(((df["source"] == "alcd") & (df["sub_class"] != "")).sum()),
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    STATS.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(OUT, index=False)
    STATS.write_text(json.dumps(stats, ensure_ascii=False, indent=2))
    print(json.dumps(stats, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
