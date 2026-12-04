"""Comparison model: BiLSTM (recurrent network) for multi-label keyphrase assignment.

Run: python -m src.train_bilstm --variant gold

The summary is split into sub-words with the AraBERT tokenizer (only the
tokenizer is reused; no pretrained weights). Embeddings are learned from
scratch, a 2-layer bidirectional LSTM reads the sequence, attention pooling
turns it into one vector, and a linear layer gives one sigmoid per keyphrase.
Labels, loss, early stopping and metrics are the same as src/train_bert.py, so
the two models differ only in the network.
"""

import argparse
import json
import time
from pathlib import Path

import numpy as np
import torch
from torch import nn
from torch.utils.data import DataLoader
from transformers import AutoTokenizer

from src.data import VARIANTS, load, vocabulary
from src.metrics import report
from src.train_bert import Cases, collate

ROOT = Path(__file__).resolve().parents[1]


class BiLSTM(nn.Module):
    def __init__(self, n_tokens, n_labels, emb=300, hidden=256, layers=2, dropout=0.3):
        super().__init__()
        self.emb = nn.Embedding(n_tokens, emb, padding_idx=0)
        self.lstm = nn.LSTM(emb, hidden, layers, batch_first=True, bidirectional=True, dropout=dropout)
        self.att = nn.Linear(2 * hidden, 1)
        self.drop = nn.Dropout(dropout)
        self.out = nn.Linear(2 * hidden, n_labels)

    def forward(self, input_ids, attention_mask):
        h, _ = self.lstm(self.drop(self.emb(input_ids)))
        scores = self.att(h).squeeze(-1).masked_fill(attention_mask == 0, -1e4)
        pooled = (torch.softmax(scores, 1).unsqueeze(-1) * h).sum(1)
        return self.out(self.drop(pooled))


@torch.no_grad()
def rank(model, loader, vocab, device, k=10):
    model.eval()
    preds = []
    for b in loader:
        logits = model(b["input_ids"].to(device), b["attention_mask"].to(device))
        preds += [[vocab[j] for j in row] for row in logits.topk(k, dim=1).indices.cpu().numpy()]
    return preds


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--variant", choices=VARIANTS, default="gold")
    ap.add_argument("--tokenizer", default="aubmindlab/bert-base-arabertv02")
    ap.add_argument("--min-count", type=int, default=5)
    ap.add_argument("--epochs", type=int, default=40)
    ap.add_argument("--batch-size", type=int, default=32)
    ap.add_argument("--lr", type=float, default=2e-3)
    ap.add_argument("--max-len", type=int, default=256)
    ap.add_argument("--patience", type=int, default=6)
    ap.add_argument("--max-pos-weight", type=float, default=30.0)
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()
    torch.manual_seed(args.seed)
    np.random.seed(args.seed)
    device = "cuda" if torch.cuda.is_available() else "cpu"

    train, val, test = load(args.variant)
    vocab = vocabulary(train, args.min_count)
    index = {k: i for i, k in enumerate(vocab)}
    tok = AutoTokenizer.from_pretrained(args.tokenizer)
    mk = lambda df, shuffle: DataLoader(Cases(df, tok, index, args.max_len), batch_size=args.batch_size,
                                        shuffle=shuffle, collate_fn=collate(tok))
    tr, va, te = mk(train, True), mk(val, False), mk(test, False)

    model = BiLSTM(len(tok), len(vocab)).to(device)
    opt = torch.optim.AdamW(model.parameters(), lr=args.lr, weight_decay=0.01)
    sched = torch.optim.lr_scheduler.ReduceLROnPlateau(opt, mode="max", factor=0.5, patience=2)
    pos = tr.dataset.y.sum(0)
    pos_weight = torch.tensor(np.clip(np.sqrt((len(tr.dataset) - pos) / np.maximum(pos, 1)), 1, args.max_pos_weight),
                              dtype=torch.float32, device=device)
    loss_fn = nn.BCEWithLogitsLoss(pos_weight=pos_weight)

    name = f"bilstm_{args.variant}"
    ckpt = ROOT / "models" / name
    ckpt.mkdir(parents=True, exist_ok=True)
    best, bad, history = -1.0, 0, []
    for epoch in range(1, args.epochs + 1):
        model.train()
        t0, loss_sum = time.time(), 0.0
        for b in tr:
            logits = model(b["input_ids"].to(device), b["attention_mask"].to(device))
            loss = loss_fn(logits, b["labels"].to(device))
            opt.zero_grad(set_to_none=True)
            loss.backward()
            nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            opt.step()
            loss_sum += loss.item()
        val_res = report(rank(model, va, vocab, device), val.keyphrases)
        f1 = val_res["exact"]["F1@5"]
        sched.step(f1)
        history.append({"epoch": epoch, "loss": round(loss_sum / len(tr), 5), "val_F1@5": f1,
                        "val_partial_F1@5": val_res["partial"]["F1@5"], "sec": round(time.time() - t0)})
        print(history[-1], flush=True)
        if f1 > best:
            best, bad = f1, 0
            torch.save(model.state_dict(), ckpt / "model.pt")
            (ckpt / "vocab.json").write_text(json.dumps(vocab, ensure_ascii=False))
        else:
            bad += 1
            if bad >= args.patience:
                break

    model.load_state_dict(torch.load(ckpt / "model.pt", map_location=device))
    val_pred, test_pred = rank(model, va, vocab, device), rank(model, te, vocab, device)
    result = {
        "model": "bilstm", "variant": args.variant, "train_rows": len(train), "labels": len(vocab),
        "params": sum(p.numel() for p in model.parameters()), "args": vars(args), "history": history,
        "val": report(val_pred, val.keyphrases, vocab),
        "test": report(test_pred, test.keyphrases, vocab),
        "examples": [{"id": i, "gold": list(g), "pred": p[:5]} for i, g, p in
                     zip(test.id[:15], test.keyphrases[:15], test_pred[:15])],
    }
    out = ROOT / "reports" / "results" / f"{name}.json"
    out.write_text(json.dumps(result, ensure_ascii=False, indent=2))
    print(json.dumps({k: result[k] for k in ("model", "variant", "train_rows", "labels", "params", "val", "test")},
                     ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
