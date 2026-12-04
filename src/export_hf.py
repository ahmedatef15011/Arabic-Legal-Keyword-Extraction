"""Export the processed dataset to a Hugging Face dataset repo.

Run: python -m src.export_hf --repo <user>/arabic-legal-keyphrases [--public]

Files:
  data/train.parquet        ALCD train (human keyphrases) + BoG (LLM keyphrases) = silver training set
  data/validation.parquet   ALCD, human keyphrases
  data/test.parquet         ALCD, human keyphrases
  data/paraphrases.parquet  one LLM paraphrase per training case (augmented variant)
  data/glm5_validation_labels.parquet  LLM keyphrases for the validation cases (annotator check only)
"""

import argparse
import json
import tempfile
from pathlib import Path

import pandas as pd
from huggingface_hub import HfApi

from src.data import CASES, LLM, load

ROOT = Path(__file__).resolve().parents[1]
COLUMNS = ["id", "source", "summary", "text", "keyphrases", "label_origin", "category", "category_en",
           "super_class", "sub_class", "text_truncated", "n_tokens"]


def jsonl(name):
    return [json.loads(line) for line in (LLM / f"{name}.jsonl").read_text().splitlines() if line.strip()]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True)
    ap.add_argument("--public", action="store_true")
    args = ap.parse_args()

    train, val, test = load("silver")
    ids = set(pd.read_parquet(CASES, columns=["id", "split"]).query("split == 'val'").id)
    labels = jsonl("label")

    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp)
        (out / "data").mkdir()
        for name, df in [("train", train), ("validation", val), ("test", test)]:
            df[COLUMNS].to_parquet(out / "data" / f"{name}.parquet", index=False)
        pd.DataFrame(jsonl("paraphrase"))[["id", "paraphrase"]].to_parquet(out / "data" / "paraphrases.parquet", index=False)
        pd.DataFrame([r for r in labels if r["id"] in ids])[["id", "keyphrases", "model"]].to_parquet(
            out / "data" / "glm5_validation_labels.parquet", index=False)
        card = (ROOT / "docs" / "hf_dataset_card.md").read_text().format(
            train=len(train), val=len(val), test=len(test), total=len(train) + len(val) + len(test),
            alcd=int((train.source == "alcd").sum()), bog=int((train.source == "bog").sum()))
        (out / "README.md").write_text(card)
        api = HfApi()
        api.create_repo(args.repo, repo_type="dataset", private=not args.public, exist_ok=True)
        api.upload_folder(repo_id=args.repo, repo_type="dataset", folder_path=out,
                          commit_message="Upload Arabic legal keyphrase dataset")
    print(f"https://huggingface.co/datasets/{args.repo}")


if __name__ == "__main__":
    main()
