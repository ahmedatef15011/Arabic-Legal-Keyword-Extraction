"""Build the Phase 2 deck: python presentation/phase2/build.py

Writes presentation/phase2.html, one offline file (fonts, results and script
inlined). Numbers come from reports/results/*.json. Pages for the PDF backup
are printed from the same file.
"""

import base64
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
RESULTS = HERE.parents[1] / "reports" / "results"
FONTS = [("Literata", "literata-latin-opsz-normal", "200 900", "normal"), ("Literata", "literata-latin-wght-italic", "200 900", "italic"),
         ("Figtree", "figtree-latin-wght-normal", "300 900", "normal"),
         ("Amiri", "amiri-arabic-400-normal", "400", "normal"), ("Amiri", "amiri-arabic-700-normal", "700", "normal")]

results = {name: json.loads((RESULTS / f"{file}.json").read_text(encoding="utf-8")) for name, file in {
    "editor": "bert-base-arabertv02_gold", "llm": "bert-base-arabertv02_silver", "para": "bert-base-arabertv02_augmented",
    "coverage": "coverage", "gate": "semantic_gate", "e5": "semantic_e5", "t5": "arat5v2_lora_silver", "comb": "combined"}.items()}
# Include only the fields used by the offline slides.
for key in ("editor", "llm", "para", "t5"):
    results[key] = {k: v for k, v in results[key].items()
                    if k in ("labels", "history", "trainable_params", "total_params", "test")}
for key in ("editor", "llm", "para"):
    results[key]["test"] = {"exact": results[key]["test"]["exact"]}
case_ids = {"alcd_2030", "alcd_530"}
predictions = json.loads((RESULTS / "predictions_silver.json").read_text(encoding="utf-8"))
results["examples"] = {
    row["id"]: {"editor": row["gold"], "picks": [phrase for phrase, _ in row["pred"][:5]]}
    for row in predictions if row["id"] in case_ids
}
if results["examples"].keys() != case_ids:
    raise ValueError("Missing AraBERT test example")
faces = "".join(
    f"@font-face{{font-family:{n};font-weight:{w};font-style:{s};src:url(data:font/woff2;base64,"
    f"{base64.b64encode((HERE.parent / 'fonts' / (f + '.woff2')).read_bytes()).decode()})}}" for n, f, w, s in FONTS)
r = results["t5"]
r["pct"] = 100 * r["trainable_params"] / r["total_params"]
html = (HERE / "slides.html").read_text(encoding="utf-8")
if any(marker in html for marker in ("TITLE_", "TEXT_", "N_", "<!--RESULTS-->")):
    raise ValueError("Unfinished slide content")
html = html.replace("/*CSS*/", faces + (HERE / "deck.css").read_text(encoding="utf-8"))
html = html.replace("/*DATA*/", f"const R={json.dumps(results, ensure_ascii=False)};").replace("/*JS*/", (HERE / "deck.js").read_text(encoding="utf-8"))
html = html.replace("/*SLIDEJS*/", (HERE / "slides.js").read_text(encoding="utf-8") + "\nfit();show((+location.hash.slice(1)||1)-1);")
(HERE.parent / "phase2.html").write_text(html, encoding="utf-8")
print("wrote", HERE.parent / "phase2.html", f"{len(html) / 1e6:.1f} MB")
