"""Main model: fine-tuned Arabic BERT for multi-label keyphrase assignment.

Run: python -m src.train_bert --variant gold [--model aubmindlab/bert-base-arabertv02]

The [CLS] representation of the case summary feeds a linear layer with one
sigmoid output per keyphrase in the training vocabulary (binary cross-entropy).
At inference the keyphrases are ranked by probability and the top k returned.
The epoch with the best validation F1@5 is kept and then scored on test.
"""

import argparse
import json
import time
from pathlib import Path

import numpy as np
import torch
from torch.utils.data import DataLoader, Dataset
from transformers import AutoModelForSequenceClassification, AutoTokenizer, get_linear_schedule_with_warmup

from src.data import VARIANTS, load, vocabulary
from src.metrics import report

ROOT = Path(__file__).resolve().parents[1]


class Cases(Dataset):
    def __init__(self, df, tok, index, max_len):
        self.enc = tok(df.summary.tolist(), truncation=True, max_length=max_len)
        self.y = np.zeros((len(df), len(index)), np.float32)
        for i, ks in enumerate(df.keyphrases):
            for k in ks:
                if k in index:
                    self.y[i, index[k]] = 1

    def __len__(self):
        return len(self.y)

    def __getitem__(self, i):
        return {"input_ids": self.enc["input_ids"][i], "attention_mask": self.enc["attention_mask"][i], "labels": self.y[i]}


def collate(tok):
    def fn(batch):
        labels = torch.tensor(np.stack([b.pop("labels") for b in batch]))
        out = tok.pad(batch, return_tensors="pt")
        out["labels"] = labels
        return out
    return fn


@torch.no_grad()
def rank(model, loader, vocab, device, k=10):
    model.eval()
    preds = []
    for b in loader:
        b = {n: t.to(device) for n, t in b.items() if n != "labels"}
        with torch.autocast("cuda", dtype=torch.float16, enabled=device == "cuda"):
            logits = model(**b).logits.float()
        for row in logits.topk(k, dim=1).indices.cpu().numpy():
            preds.append([vocab[j] for j in row])
    return preds


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--variant", choices=VARIANTS, default="gold")
    ap.add_argument("--model", default="aubmindlab/bert-base-arabertv02")
    ap.add_argument("--min-count", type=int, default=5)
    ap.add_argument("--epochs", type=int, default=25)
    ap.add_argument("--batch-size", type=int, default=16)
    ap.add_argument("--lr", type=float, default=5e-5)
    ap.add_argument("--max-len", type=int, default=256)
    ap.add_argument("--patience", type=int, default=5)
    ap.add_argument("--head-lr", type=float, default=1e-3, help="learning rate of the new classification layer")
    ap.add_argument("--max-pos-weight", type=float, default=30.0, help="cap on per-label positive weight (sqrt(neg/pos))")
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--accum", type=int, default=1, help="gradient accumulation steps")
    ap.add_argument("--low-mem", action="store_true", help="gradient checkpointing + 8-bit AdamW")
    args = ap.parse_args()
    torch.manual_seed(args.seed)
    np.random.seed(args.seed)
    device = "cuda" if torch.cuda.is_available() else "cpu"

    train, val, test = load(args.variant)
    vocab = vocabulary(train, args.min_count)
    index = {k: i for i, k in enumerate(vocab)}
    tok = AutoTokenizer.from_pretrained(args.model)
    model = AutoModelForSequenceClassification.from_pretrained(
        args.model, num_labels=len(vocab), problem_type="multi_label_classification").to(device)

    mk = lambda df, shuffle: DataLoader(Cases(df, tok, index, args.max_len), batch_size=args.batch_size,
                                        shuffle=shuffle, collate_fn=collate(tok))
    tr, va, te = mk(train, True), mk(val, False), mk(test, False)
    head = [p for n, p in model.named_parameters() if n.startswith("classifier")]
    body = [p for n, p in model.named_parameters() if not n.startswith("classifier")]
    groups = [{"params": body, "lr": args.lr}, {"params": head, "lr": args.head_lr}]
    if args.low_mem:
        import bitsandbytes as bnb
        model.gradient_checkpointing_enable()
        opt = bnb.optim.AdamW8bit(groups, weight_decay=0.01)
    else:
        opt = torch.optim.AdamW(groups, weight_decay=0.01)
    pos = tr.dataset.y.sum(0)
    pos_weight = torch.tensor(np.clip(np.sqrt((len(tr.dataset) - pos) / np.maximum(pos, 1)), 1, args.max_pos_weight),
                              dtype=torch.float32, device=device)
    loss_fn = torch.nn.BCEWithLogitsLoss(pos_weight=pos_weight)
    steps = len(tr) * args.epochs // args.accum
    sched = get_linear_schedule_with_warmup(opt, int(0.06 * steps), steps)
    scaler = torch.amp.GradScaler(enabled=device == "cuda")

    name = f"{args.model.split('/')[-1]}_{args.variant}"
    ckpt = ROOT / "models" / name
    best, bad, history = -1.0, 0, []
    for epoch in range(1, args.epochs + 1):
        model.train()
        t0, loss_sum = time.time(), 0.0
        for step, b in enumerate(tr, 1):
            b = {n: t.to(device) for n, t in b.items()}
            labels = b.pop("labels")
            with torch.autocast("cuda", dtype=torch.float16, enabled=device == "cuda"):
                logits = model(**b).logits
            loss = loss_fn(logits.float(), labels)
            scaler.scale(loss / args.accum).backward()
            loss_sum += loss.item()
            if step % args.accum == 0 or step == len(tr):
                scaler.unscale_(opt)
                torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
                scaler.step(opt)
                scaler.update()
                sched.step()
                opt.zero_grad(set_to_none=True)
        val_res = report(rank(model, va, vocab, device), val.keyphrases)
        f1 = val_res["exact"]["F1@5"]
        history.append({"epoch": epoch, "loss": round(loss_sum / len(tr), 5), "val_F1@5": f1,
                        "val_partial_F1@5": val_res["partial"]["F1@5"], "sec": round(time.time() - t0)})
        print(history[-1], flush=True)
        if f1 > best:
            best, bad = f1, 0
            model.save_pretrained(ckpt)
            tok.save_pretrained(ckpt)
            (ckpt / "vocab.json").write_text(json.dumps(vocab, ensure_ascii=False))
        else:
            bad += 1
            if bad >= args.patience:
                break

    model = AutoModelForSequenceClassification.from_pretrained(ckpt).to(device)
    val_pred, test_pred = rank(model, va, vocab, device), rank(model, te, vocab, device)
    result = {
        "model": args.model, "variant": args.variant, "train_rows": len(train), "labels": len(vocab),
        "args": vars(args), "history": history,
        "val": report(val_pred, val.keyphrases, vocab),
        "test": report(test_pred, test.keyphrases, vocab),
        "examples": [{"id": i, "gold": list(g), "pred": p[:5]} for i, g, p in
                     zip(test.id[:15], test.keyphrases[:15], test_pred[:15])],
    }
    out = ROOT / "reports" / "results" / f"{name}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, ensure_ascii=False, indent=2))
    print(json.dumps({k: result[k] for k in ("model", "variant", "train_rows", "labels", "val", "test")}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
