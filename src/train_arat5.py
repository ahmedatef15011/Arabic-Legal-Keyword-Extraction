"""Generation model: AraT5v2 with LoRA adapters that writes the keyphrase list.

Run: python -m src.train_arat5 --variant silver

The encoder reads the case summary and the decoder writes the keyphrases as
text separated by "، ", so it can produce keyphrases outside AraBERT's label
list. Only the LoRA adapters are trained. Beam search returns several lists;
their distinct keyphrases, in beam order, are the ranked prediction.
Training data, validation, test and metrics are the same as src/train_bert.py.
"""

import argparse
import json
import time
from pathlib import Path

import torch
from huggingface_hub import hf_hub_download
from peft import LoraConfig, PeftModel, get_peft_model, get_peft_model_state_dict, set_peft_model_state_dict
from torch.utils.data import DataLoader
from transformers import AutoModelForSeq2SeqLM, PreTrainedTokenizerFast, get_linear_schedule_with_warmup

from src.data import VARIANTS, load
from src.metrics import report
from src.text import tokens

ROOT = Path(__file__).resolve().parents[1]
SEP = "، "


def amp():
    # T5 overflows in float16, so GPUs without bfloat16 (T4) run in full precision.
    return torch.autocast("cuda", dtype=torch.bfloat16, enabled=torch.cuda.is_bf16_supported(including_emulation=False))


def parse(text):
    """Split generated text into distinct normalized keyphrases, in order."""
    return list(dict.fromkeys(p for p in (" ".join(tokens(x)) for x in text.split(SEP.strip())) if p))


def merge(beams, k=10):
    return list(dict.fromkeys(p for b in beams for p in parse(b)))[:k]


@torch.no_grad()
def generate(model, tok, texts, args, batch=32):
    """Return the raw beam outputs (best first) for every text."""
    model.eval()
    out = []
    for i in range(0, len(texts), batch):
        enc = tok(texts[i:i + batch], truncation=True, max_length=args.max_len, padding=True, return_tensors="pt").to("cuda")
        with amp():
            ids = model.generate(input_ids=enc["input_ids"], attention_mask=enc["attention_mask"],
                                 max_new_tokens=args.max_target, num_beams=args.beams, num_return_sequences=args.beams)
        dec = tok.batch_decode(ids, skip_special_tokens=True)
        out += [dec[j:j + args.beams] for j in range(0, len(dec), args.beams)]
    return out


def scores(beams, golds):
    return {"best_beam": report([parse(b[0]) for b in beams], golds), "merged_beams": report([merge(b) for b in beams], golds)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--variant", choices=VARIANTS, default="silver")
    ap.add_argument("--model", default="UBC-NLP/AraT5v2-base-1024")
    ap.add_argument("--epochs", type=int, default=20)
    ap.add_argument("--batch-size", type=int, default=16)
    ap.add_argument("--lr", type=float, default=1e-3)
    ap.add_argument("--rank", type=int, default=16)
    ap.add_argument("--max-len", type=int, default=384)
    ap.add_argument("--max-target", type=int, default=64)
    ap.add_argument("--beams", type=int, default=5)
    ap.add_argument("--patience", type=int, default=4)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--name", default=None)
    ap.add_argument("--resume", action="store_true", help="continue from last.pt, written after every epoch")
    args = ap.parse_args()
    torch.manual_seed(args.seed)

    train, val, test = load(args.variant)
    tok = PreTrainedTokenizerFast(tokenizer_file=hf_hub_download(args.model, "tokenizer.json"),
                                  eos_token="</s>", pad_token="<pad>", unk_token="<unk>")
    base = AutoModelForSeq2SeqLM.from_pretrained(args.model, dtype=torch.float32)
    model = get_peft_model(base, LoraConfig(task_type="SEQ_2_SEQ_LM", r=args.rank, lora_alpha=2 * args.rank, lora_dropout=0.1,
                                            target_modules=["q", "k", "v", "o", "wi_0", "wi_1", "wo"])).cuda()
    trainable, total = model.get_nb_trainable_parameters()
    print(f"trainable {trainable:,} of {total:,} ({trainable / total:.2%})", flush=True)

    def collate(rows):
        enc = tok([s for s, _ in rows], truncation=True, max_length=args.max_len, padding=True, return_tensors="pt")
        lab = tok([SEP.join(k) for _, k in rows], truncation=True, max_length=args.max_target, padding=True, return_tensors="pt")
        return enc["input_ids"], enc["attention_mask"], lab["input_ids"].masked_fill(lab["attention_mask"] == 0, -100)

    loader = DataLoader(list(zip(train.summary, train.keyphrases)), batch_size=args.batch_size, shuffle=True, collate_fn=collate)
    opt = torch.optim.AdamW([p for p in model.parameters() if p.requires_grad], lr=args.lr, weight_decay=0.01)
    steps = len(loader) * args.epochs
    sched = get_linear_schedule_with_warmup(opt, int(0.05 * steps), steps)

    name = args.name or f"arat5v2_lora_{args.variant}"
    ckpt = ROOT / "models" / name
    ckpt.mkdir(parents=True, exist_ok=True)
    best, bad, history = -1.0, 0, []
    if args.resume:
        state = torch.load(ckpt / "last.pt", map_location="cpu", weights_only=True)
        set_peft_model_state_dict(model, state["lora"])
        opt.load_state_dict(state["opt"])
        sched.load_state_dict(state["sched"])
        best, bad, history = state["best"], state["bad"], state["history"]
        torch.manual_seed(args.seed + len(history))
    for epoch in range(len(history) + 1, args.epochs + 1):
        if bad >= args.patience:
            break
        model.train()
        t0, loss_sum = time.time(), 0.0
        for ids, mask, labels in loader:
            with amp():
                loss = model(input_ids=ids.cuda(), attention_mask=mask.cuda(), labels=labels.cuda()).loss
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            opt.step()
            sched.step()
            opt.zero_grad(set_to_none=True)
            loss_sum += loss.item()
        train_sec = round(time.time() - t0)
        beams = generate(model, tok, val.summary.tolist(), args)
        res = scores(beams, val.keyphrases)
        f1 = max(r["exact"]["F1@5"] for r in res.values())
        history.append({"epoch": epoch, "loss": round(loss_sum / len(loader), 4), "train_sec": train_sec,
                        **{f"val_F1@5_{d}": r["exact"]["F1@5"] for d, r in res.items()}})
        print(history[-1], beams[0][0], flush=True)
        if f1 > best:
            best, bad = f1, 0
            model.save_pretrained(ckpt)
        else:
            bad += 1
        torch.save({"lora": get_peft_model_state_dict(model), "opt": opt.state_dict(), "sched": sched.state_dict(),
                    "best": best, "bad": bad, "history": history}, ckpt / "last.tmp")
        (ckpt / "last.tmp").replace(ckpt / "last.pt")

    del model
    base = AutoModelForSeq2SeqLM.from_pretrained(args.model, dtype=torch.float32)
    model = PeftModel.from_pretrained(base, ckpt).cuda()
    result = {"model": args.model, "variant": args.variant, "train_rows": len(train), "trainable_params": trainable,
              "total_params": total, "peak_gpu_gb": round(torch.cuda.max_memory_allocated() / 1e9, 1),
              "gpu": torch.cuda.get_device_name(), "args": vars(args), "history": history}
    for split, df in (("val", val), ("test", test)):
        beams = generate(model, tok, df.summary.tolist(), args)
        result[split] = scores(beams, df.keyphrases)
        (ROOT / "reports" / "results" / f"generations_{name}_{split}.json").write_text(json.dumps(
            [{"id": i, "gold": list(g), "beams": b} for i, g, b in zip(df.id, df.keyphrases, beams)], ensure_ascii=False, indent=1))
    (ROOT / "reports" / "results" / f"{name}.json").write_text(json.dumps(result, ensure_ascii=False, indent=2))
    print(json.dumps({k: result[k] for k in ("val", "test")}, indent=2))


if __name__ == "__main__":
    main()
