"""Gemini-based keyphrase annotation (silver labels) and summary paraphrasing.

Usage
  python -m src.llm models                       # list models available to the key
  python -m src.llm label --split val            # annotate ALCD validation cases (to measure annotator quality)
  python -m src.llm label --source bog           # annotate BoG training cases (silver labels)
  python -m src.llm paraphrase                   # one paraphrase per training case

Providers (keys in .env): Gemini/Gemma models use GEMINI_API_KEY; any other
model id goes to the OpenAI-compatible Bedrock Mantle endpoint
(BEDROCK_BASE_URL, BEDROCK_API_KEY), e.g. zai.glm-5, moonshotai.kimi-k2.5.
Model: GEMINI_MODEL or --model.
Results are appended to data/llm/<task>.jsonl and the run resumes where it stopped.

Annotation method (retrieval-augmented few-shot):
  For each batch of cases, the prompt contains the human keyphrases of the most
  similar ALCD *training* cases (TF-IDF cosine on summaries) plus a controlled
  vocabulary of the most frequent ALCD training keyphrases. The model returns
  3-7 short keyphrases per case ordered from general to specific, the same way
  the Board of Grievances editors index ALCD. Validation/test gold labels are
  never shown to the model.
"""

import argparse
import collections
import json
import os
import random
import re
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Lock

import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.neighbors import NearestNeighbors

from src.text import keyphrases as parse_keyphrases
from src.text import tokens

ROOT = Path(__file__).resolve().parents[1]
CASES = ROOT / "data" / "processed" / "cases.parquet"
OUT_DIR = ROOT / "data" / "llm"
API = "https://generativelanguage.googleapis.com/v1beta"
VOCAB_SIZE = 300
SHOTS_PER_CASE = 3

LABEL_INSTRUCTIONS = """أنت مفهرس قانوني في ديوان المظالم بالمملكة العربية السعودية.
مهمتك: لكل قضية، استخرج "الموضوعات" (الكلمات المفتاحية القانونية) كما يفعل مفهرسو مجموعة الأحكام.
القواعد:
- من 3 إلى 7 عبارات لكل قضية، مرتبة من العام إلى الخاص (أولها نوع النزاع العام مثل: عقد، تعويض، اختصاص، قرار إداري، خدمة مدنية).
- كل عبارة قصيرة (كلمة إلى ست كلمات)، اسمية، بدون شرح أو جمل كاملة أو أرقام مواد.
- استخدم عبارات من المعجم المرفق كلما انطبقت، ويجوز إضافة عبارات خاصة جديدة عند الحاجة.
- لا تكرر العبارات.
أعد JSON فقط بالشكل: {"cases": [{"id": "...", "keyphrases": ["...", "..."]}]}"""

PARAPHRASE_INSTRUCTIONS = """أعد صياغة ملخص كل قضية قانونية باللغة العربية الفصحى بأسلوب مختلف في الألفاظ وترتيب الجمل،
مع الحفاظ التام على الوقائع والأطراف والطلبات والحكم والمصطلحات القانونية، ودون إضافة معلومات أو حذفها.
اجعل الطول قريبًا من الأصل.
أعد JSON فقط بالشكل: {"cases": [{"id": "...", "paraphrase": "..."}]}"""


def load_env():
    env = ROOT / ".env"
    if env.exists():
        for line in env.read_text().splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip("'\""))
    return os.environ.get("GEMINI_API_KEY", "")


def is_gemini(model):
    return model.startswith(("gemini", "gemma"))


def generate_openai(model, instructions, payload, temperature, retries=5):
    """Bedrock Mantle (OpenAI-compatible chat completions)."""
    base, key = os.environ.get("BEDROCK_BASE_URL"), os.environ.get("BEDROCK_API_KEY")
    if not (base and key):
        sys.exit("BEDROCK_BASE_URL / BEDROCK_API_KEY missing in .env")
    body = json.dumps({
        "model": model, "temperature": temperature, "max_tokens": 16000,
        "response_format": {"type": "json_object"},
        "messages": [{"role": "system", "content": instructions}, {"role": "user", "content": payload}],
    }).encode()
    for attempt in range(retries):
        req = urllib.request.Request(f"{base.rstrip('/')}/chat/completions", data=body,
                                     headers={"Content-Type": "application/json", "Authorization": f"Bearer {key}"})
        try:
            with urllib.request.urlopen(req, timeout=600) as r:
                resp = json.load(r)
            break
        except urllib.error.HTTPError as e:
            msg = e.read().decode(errors="replace")[:300]
            if e.code in (429, 500, 502, 503, 504) and attempt < retries - 1:
                time.sleep(min(60, 2 ** attempt * 5) + random.random())
                continue
            raise RuntimeError(f"HTTP {e.code}: {msg}") from None
        except (urllib.error.URLError, TimeoutError):
            if attempt == retries - 1:
                raise
            time.sleep(2 ** attempt * 3)
    text = resp["choices"][0]["message"]["content"] or ""
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.S)
    usage = resp.get("usage", {})
    return json.loads(text[text.find("{"):text.rfind("}") + 1])["cases"], {
        "promptTokenCount": usage.get("prompt_tokens", 0), "candidatesTokenCount": usage.get("completion_tokens", 0)}


def request(path, key, body=None, retries=4):
    url = f"{API}/{path}"
    data = json.dumps(body).encode() if body is not None else None
    for attempt in range(retries):
        req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json", "x-goog-api-key": key})
        try:
            with urllib.request.urlopen(req, timeout=180) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            msg = e.read().decode(errors="replace")[:300]
            if e.code in (429, 500, 502, 503, 504) and attempt < retries - 1:
                time.sleep(min(60, 2 ** attempt * 5) + random.random())
                continue
            raise RuntimeError(f"HTTP {e.code}: {msg}") from None
        except (urllib.error.URLError, TimeoutError):
            if attempt == retries - 1:
                raise
            time.sleep(2 ** attempt * 3)


def generate(key, model, instructions, payload, temperature):
    if not is_gemini(model):
        return generate_openai(model, instructions, payload, temperature)
    body = {
        "systemInstruction": {"parts": [{"text": instructions}]},
        "contents": [{"role": "user", "parts": [{"text": payload}]}],
        "generationConfig": {"temperature": temperature, "responseMimeType": "application/json"},
    }
    resp = request(f"models/{model}:generateContent", key, body)
    text = "".join(p.get("text", "") for p in resp["candidates"][0]["content"]["parts"] if not p.get("thought"))
    usage = resp.get("usageMetadata", {})
    return json.loads(text[text.find("{"):text.rfind("}") + 1])["cases"], usage


def done_ids(path):
    if not path.exists():
        return set()
    return {json.loads(line)["id"] for line in path.read_text().splitlines() if line.strip()}


class FewShot:
    """Nearest ALCD training cases with their human keyphrases."""

    def __init__(self, df):
        self.train = df[(df.source == "alcd") & (df.split == "train")].reset_index(drop=True)
        norm = lambda s: " ".join(tokens(s))
        self.vec = TfidfVectorizer(ngram_range=(1, 2), min_df=2, sublinear_tf=True)
        X = self.vec.fit_transform(self.train.summary.map(norm))
        self.nn = NearestNeighbors(n_neighbors=SHOTS_PER_CASE + 1, metric="cosine").fit(X)
        self.norm = norm
        counts = collections.Counter(k for ks in self.train.keyphrases for k in ks)
        self.vocab = [k for k, _ in counts.most_common(VOCAB_SIZE)]

    def shots(self, summaries, ids):
        _, idx = self.nn.kneighbors(self.vec.transform([self.norm(s) for s in summaries]))
        seen, out = set(ids), []
        for row in idx:
            for i in row[:SHOTS_PER_CASE]:
                r = self.train.iloc[i]
                if r.id not in seen:
                    seen.add(r.id)
                    out.append({"summary": r.summary, "keyphrases": list(r.keyphrases)})
        return out


def label_payload(fewshot, batch):
    shots = fewshot.shots(batch.summary.tolist(), batch.id.tolist())
    lines = ["المعجم (أكثر الموضوعات تكرارًا):", "، ".join(fewshot.vocab), "", "أمثلة مفهرسة من قضايا مشابهة:"]
    for s in shots:
        lines.append(json.dumps(s, ensure_ascii=False))
    lines += ["", "القضايا المطلوب فهرستها:"]
    for r in batch.itertuples():
        case = {"id": r.id, "summary": r.summary}
        if r.sub_class:
            case["التصنيف"] = f"{r.super_class} / {r.sub_class}"
        lines.append(json.dumps(case, ensure_ascii=False))
    return "\n".join(lines)


def paraphrase_payload(batch):
    return "\n".join(json.dumps({"id": r.id, "summary": r.summary}, ensure_ascii=False) for r in batch.itertuples())


def run(task, df, key, model, batch_size, workers, limit, fallbacks=()):
    fallbacks = list(fallbacks)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    out = OUT_DIR / f"{task}.jsonl"
    todo = df[~df.id.isin(done_ids(out))]
    if limit:
        todo = todo.head(limit)
    print(f"{task}: {len(todo)} cases to do with {model}", flush=True)
    fewshot = FewShot(pd.read_parquet(CASES)) if task == "label" else None
    batches = [todo.iloc[i:i + batch_size] for i in range(0, len(todo), batch_size)]
    lock, stats = Lock(), collections.Counter()

    def work(batch):
        if task == "label":
            payload, instr, temp = label_payload(fewshot, batch), LABEL_INSTRUCTIONS, 0.2
        else:
            payload, instr, temp = paraphrase_payload(batch), PARAPHRASE_INSTRUCTIONS, 0.8
        for m in [model] + fallbacks:
            try:
                results, usage = generate(key, m, instr, payload, temp)
                break
            except Exception as e:  # try the next model; failed batches are retried on the next run
                err = e
        else:
            with lock:
                stats["failed_batches"] += 1
                print("batch failed:", str(err)[:200], flush=True)
            return
        wanted = set(batch.id)
        with lock, out.open("a") as f:
            for r in results:
                if r.get("id") not in wanted:
                    continue
                wanted.discard(r["id"])
                if task == "label":
                    phrases = []
                    for p in r.get("keyphrases", []):
                        phrases += [x for x in parse_keyphrases(p) if x not in phrases]
                    if not phrases:
                        continue
                    rec = {"id": r["id"], "keyphrases": phrases[:7], "model": m}
                else:
                    text = str(r.get("paraphrase", "")).strip()
                    if len(tokens(text)) < 10:
                        continue
                    rec = {"id": r["id"], "paraphrase": text, "model": m}
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
                stats["ok"] += 1
            stats["missing"] += len(wanted)
            stats["tokens_in"] += usage.get("promptTokenCount", 0)
            stats["tokens_out"] += usage.get("candidatesTokenCount", 0)
            stats["batches"] += 1
            if stats["batches"] % 10 == 0:
                print(dict(stats), flush=True)

    with ThreadPoolExecutor(workers) as pool:
        list(pool.map(work, batches))
    print("finished:", dict(stats))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("task", choices=["models", "label", "paraphrase"])
    ap.add_argument("--model", default=os.environ.get("GEMINI_MODEL"))
    ap.add_argument("--split", choices=["train", "val", "test"])
    ap.add_argument("--source", choices=["alcd", "bog"])
    ap.add_argument("--batch-size", type=int, default=8)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--fallback", nargs="*", default=[])
    args = ap.parse_args()
    key = load_env()

    if args.task == "models":
        for m in request("models?pageSize=1000", key)["models"]:
            if "generateContent" in m.get("supportedGenerationMethods", []):
                print(m["name"].removeprefix("models/"), "-", m.get("displayName", ""))
        return
    if not args.model:
        sys.exit("pass --model or set GEMINI_MODEL (see: python -m src.llm models)")

    df = pd.read_parquet(CASES)
    if args.task == "label":
        if args.split == "test":
            sys.exit("test cases are never sent to the annotator")
        sel = df
        if args.split:
            sel = sel[sel.split == args.split]
        if args.source:
            sel = sel[sel.source == args.source]
        if args.source != "bog" and args.split != "val":
            sys.exit("label either --source bog (silver labels) or --split val (annotator check)")
    else:
        sel = df[df.split == "train"]
    run(args.task, sel, key, args.model, args.batch_size if args.task == "label" else max(1, args.batch_size // 2), args.workers, args.limit, args.fallback)


if __name__ == "__main__":
    main()
