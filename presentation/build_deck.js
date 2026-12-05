// Phase 1 deck, editorial style. Run: NODE_PATH=<dir with pptxgenjs> PPTX_SKILL=<pptx skill dir> node presentation/build_deck.js
// Numbers come from reports/results/*.json; Arabic examples are real test-set predictions
// (reports/results/predictions_*.json), keyphrases shown in the dataset's normalized spelling.
const path = require("path");
const pptxgen = require("pptxgenjs");
const { applyTheme } = require(process.env.PPTX_SKILL + "/scripts/apply_theme.js");

const THEME = {
  name: "Law Library",
  headFontFace: "Cambria",
  bodyFontFace: "Calibri",
  colors: {
    dk1: "17241F", lt1: "F1EADB", dk2: "22332C", lt2: "BDB8A8",
    accent1: "D4A853", accent2: "8A978E", accent3: "3A4C44",
    accent4: "2A3B34", accent5: "6E8378", accent6: "E8D39A",
    hlink: "D4A853", folHlink: "8A978E",
  },
};
const SERIF = THEME.headFontFace;
const AR = "Simplified Arabic"; // ships with Windows; naskh style suits the editorial look

const pres = new pptxgen();
pres.layout = "LAYOUT_16x9"; // 10 x 5.625
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
pres.title = "Arabic Legal Keyphrases: Phase 1";
const C = pres.SchemeColor;
const BG = C.text1, PANEL = C.text2, INK = C.background1, SUB = C.background2; // dark pages, cream ink
const L = 0.6, R = 9.4, W = R - L; // margins

pres.defineSlideMaster({ title: "Cover", background: { color: BG } });
pres.defineSlideMaster({
  title: "Page",
  background: { color: BG },
  objects: [
    { text: { text: "Arabic legal keyphrases  ·  Phase 1", options: { x: L, y: 0.22, w: 5, h: 0.25, fontFace: SERIF,
      fontSize: 9, italic: true, color: C.accent2, margin: 0 } } },
    { placeholder: { options: { name: "title", type: "title", x: L, y: 0.55, w: W, h: 0.75, fontSize: 32, bold: false,
      color: INK, valign: "middle", align: "left", margin: 0 }, text: "" } },
  ],
  slideNumber: { x: R - 0.5, y: 0.22, w: 0.5, h: 0.25, fontFace: SERIF, fontSize: 9, color: C.accent2, align: "right" },
});

// ---------- helpers ----------
const text = (s, t, o) => s.addText(t, { isTextBox: true, margin: 0, valign: "top", color: INK, ...o });
const serif = (s, t, o) => text(s, t, { fontFace: SERIF, ...o });
const arabic = (s, t, o) => s.addText(t, { isTextBox: true, margin: 0, valign: "top", color: INK,
  fontFace: AR, rtlMode: true, lang: "ar-SA", align: "right", ...o });
const rule = (s, x, y, w, o = {}) => s.addShape(pres.shapes.LINE, { x, y, w, h: 0,
  line: { color: o.color || C.accent3, width: o.width || 0.75, dashType: o.dash || "solid" } });
const vrule = (s, x, y, h, o = {}) => s.addShape(pres.shapes.LINE, { x, y, w: 0, h,
  line: { color: o.color || C.accent3, width: o.width || 0.75, dashType: o.dash || "solid" } });
const caption = (s, t, o) => serif(s, t, { fontSize: 10, italic: true, color: C.accent2, ...o });
const footnote = (s, t) => text(s, t, { x: L, y: 5.12, w: W, h: 0.25, fontSize: 9, color: C.accent2 });
// keyphrases inline, right to left; hits highlighted
const kp = (list, size) => list.flatMap(([t, hit], i) => [
  ...(i ? [{ text: "  ·  ", options: { color: C.accent3, fontSize: size } }] : []),
  { text: t, options: { color: hit ? C.accent1 : INK, bold: !!hit, fontSize: size } },
]);

// ---------- 1. cover ----------
{
  pres.addSection({ title: "Opening" });
  const s = pres.addSlide({ masterName: "Cover", sectionTitle: "Opening" });
  const px = 5.9;
  s.addShape(pres.shapes.RECTANGLE, { x: px, y: 0, w: 10 - px, h: 5.625, fill: { color: PANEL }, line: { color: PANEL }, objectName: "illustration panel" });
  serif(s, "Phase 1  ·  December 2026", { x: L, y: 0.55, w: 4, h: 0.3, fontSize: 12, italic: true, color: C.accent1 });
  serif(s, "Assigning keyphrases to Arabic court cases", { x: L, y: 1.6, w: 4.9, h: 2.0, fontSize: 38, color: INK, valign: "bottom" });
  serif(s, "Data, a trained model, and the plan for the whole project", { x: L, y: 3.8, w: 4.6, h: 0.7, fontSize: 15, italic: true, color: SUB });
  rule(s, L, 4.72, 4.9, { color: C.accent3 });
  text(s, "Fares AbdelWahid  ·  Ahmed Elbehiry  ·  Hazem Amir  ·  Seif Mohsen", { x: L, y: 4.85, w: 5.0, h: 0.5, fontSize: 11, color: SUB });

  // illustration: a block of case text (faint bars), a few words lifted out as keyphrases
  const right = 9.55, lineH = 0.27, top = 0.75;
  const widths = [0.42, 0.28, 0.55, 0.33, 0.47, 0.25, 0.6, 0.36, 0.3, 0.52, 0.4, 0.22];
  const picks = { 1: ["تعويض", 1], 4: ["اختصاص", 2], 7: ["عقد اداري", 4] }; // line: [word, position in line]
  for (let ln = 0; ln < 10; ln++) {
    const y = top + ln * lineH, end = ln === 9 ? 7.9 : 6.3 + (ln % 3) * 0.08;
    let x = right, k = 0;
    while (true) {
      const pick = picks[ln] && picks[ln][1] === k ? picks[ln][0] : null;
      const w = pick ? pick.length * 0.1 + 0.2 : widths[(ln * 5 + k) % widths.length];
      if (x - w < end) break;
      if (pick) {
        arabic(s, pick, { x: x - w, y: y - 0.1, w, h: 0.27, fontSize: 13, bold: true, color: C.accent1, align: "center", valign: "middle" });
      } else {
        s.addShape(pres.shapes.RECTANGLE, { x: x - w, y: y - 0.01, w, h: 0.065, fill: { color: C.accent3 }, line: { color: C.accent3, width: 0 } });
      }
      x -= w + 0.08; k++;
    }
  }
  s.addShape(pres.shapes.LINE, { x: 7.92, y: 3.3, w: 0, h: 0.42, line: { color: C.accent1, width: 1.25, endArrowType: "triangle" } });
  ["تعويض", "اختصاص", "عقد اداري"].forEach((k, i) =>
    arabic(s, k, { x: 6.3, y: 3.85 + i * 0.48, w: 3.25, h: 0.44, fontSize: 22, color: C.accent1, valign: "middle", align: "center" }));
  s.addNotes("We built a model that reads the summary of an Arabic court case and assigns the keyphrases a legal editor would write for it: the الموضوعات list. Phase 1 covers the data, a trained model with its evaluation, and the plan for the rest of the project.");
}

// ---------- 2. problem ----------
{
  pres.addSection({ title: "Problem" });
  const s = pres.addSlide({ masterName: "Page", sectionTitle: "Problem" });
  s.addText("The keyphrases aren't in the text", { placeholder: "title" });
  serif(s, "90%", { x: L, y: 1.45, w: 3.6, h: 1.2, fontSize: 80, color: C.accent1, valign: "middle" });
  text(s, "of the editors' keyphrases never appear word-for-word in the case.¹", { x: L, y: 2.75, w: 3.4, h: 0.6, fontSize: 14 });
  serif(s, "So extracting words can't work. The model assigns keyphrases from the list editors used at least five times.",
    { x: L, y: 3.6, w: 3.4, h: 1.0, fontSize: 15, italic: true, color: SUB });

  s.addShape(pres.shapes.RECTANGLE, { x: 4.45, y: 1.3, w: 10 - 4.45, h: 3.65, fill: { color: PANEL }, line: { color: PANEL }, objectName: "case panel" });
  const x = 4.8, w = R - x;
  caption(s, "Case summary, test case alcd_2030", { x, y: 1.5, w, h: 0.25 });
  rule(s, x, 1.82, w);
  arabic(s, "مطالبة المدعي بإزالة السور المقام على الأرض المخصصة لمواقف السيارات بجوار سكنه وتمكينه من الارتفاق بها - صدور حكم سابق عن ذات طلبات المدعي بعدم اختصاص الديوان ولائيا بنظر الدعوى ... - أثره: عدم جواز نظر الدعوى؛ لسبق الفصل فيها.",
    { x, y: 1.95, w, h: 1.35, fontSize: 15, lineSpacingMultiple: 1.05 });
  rule(s, x, 3.42, w);
  caption(s, "What the editor wrote", { x, y: 3.55, w, h: 0.25 });
  arabic(s, kp([["دعوي"], ["حجية الامر المقضي"], ["سبق الفصل في الدعوي"]], 17), { x, y: 3.85, w, h: 0.5 });
  caption(s, "None of the three appears in the summary.", { x, y: 4.45, w, h: 0.25, color: C.accent1 });
  footnote(s, "¹ Share of ALCD keyphrases with no exact match in their case text (Zarbah et al., 2026). This is why word extraction scored about 1% in our first attempt.");
  s.addNotes("Editors write the keyphrases themselves; about 90% are not copied from the text. That is why word extraction scored around 1%. So we turned the task into assignment: choose from the editors' own vocabulary, as Chalkidis et al. did for EU law.");
}

// ---------- 3. data ----------
{
  pres.addSection({ title: "Data" });
  const s = pres.addSlide({ masterName: "Page", sectionTitle: "Data" });
  s.addText("Three training sets, one test set", { placeholder: "title" });
  const x0 = 2.1, scale = 5.6 / 19112, h = 0.42;
  const fills = { human: INK, llm: C.accent5, para: C.accent3 };
  const rows = [
    ["gold", [[2171, "human"]], "2,171"],
    ["silver", [[2171, "human"], [7385, "llm"]], "9,556"],
    ["augmented", [[2171, "human"], [7385, "llm"], [9556, "para"]], "19,112"],
  ];
  rows.forEach(([name, parts, total], i) => {
    const y = 1.55 + i * 0.68;
    serif(s, name, { x: L, y, w: 1.4, h, fontSize: 18, valign: "middle", italic: name === "silver",
      color: name === "silver" ? C.accent1 : INK });
    let x = x0;
    parts.forEach(([n, k]) => {
      s.addShape(pres.shapes.RECTANGLE, { x, y, w: n * scale, h, fill: { color: fills[k] },
        line: { color: k === "para" ? C.accent5 : fills[k], width: 0.75 }, objectName: `${name} ${k}` });
      x += n * scale;
    });
    serif(s, total, { x: x + 0.15, y, w: 1.0, h, fontSize: 14, valign: "middle", color: SUB });
  });
  const legend = [["human", "editor keyphrases (ALCD)"], ["llm", "LLM keyphrases (Board of Grievances cases)"], ["para", "LLM paraphrases"]];
  let lx = x0;
  serif(s, "Figure 1.", { x: L, y: 3.62, w: 1.4, h: 0.25, fontSize: 10, italic: true, color: C.accent2 });
  legend.forEach(([k, t], i) => {
    s.addShape(pres.shapes.RECTANGLE, { x: lx, y: 3.68, w: 0.13, h: 0.13, fill: { color: fills[k] },
      line: { color: k === "para" ? C.accent5 : fills[k], width: 0.75 } });
    const w = [1.75, 3.0, 1.3][i];
    text(s, t, { x: lx + 0.2, y: 3.62, w, h: 0.25, fontSize: 10, color: SUB });
    lx += w + 0.35;
  });
  rule(s, L, 4.15, W);
  const note = (x, head, body) => text(s, [
    { text: head + " ", options: { fontFace: SERIF, italic: true, bold: true, color: INK } },
    { text: body, options: { color: SUB } },
  ], { x, y: 4.3, w: 4.2, h: 0.75, fontSize: 12 });
  note(L, "Test set.", "467 ALCD cases with editor keyphrases only, kept apart from their near-duplicates. LLM noise can't inflate the score.");
  note(5.2, "LLM labels, checked first.", "GLM-5 against the editors on the validation set: F1@5 35.4. Same court, same writing style.");
  s.addNotes("Two sources from the same court: ALCD, with editor keyphrases, and the Board of Grievances corpus, 7,385 more cases with none. An LLM labelled those after we measured it against the editors. Paraphrases double the training set. Validation and test are always editor-labelled ALCD cases.");
}

// ---------- 4. model ----------
{
  pres.addSection({ title: "Model" });
  const s = pres.addSlide({ masterName: "Page", sectionTitle: "Model" });
  s.addText("AraBERT picks 5 of 926 keyphrases", { placeholder: "title" });
  s.addShape(pres.shapes.RECTANGLE, { x: 5.75, y: 1.3, w: 4.25, h: 2.9, fill: { color: PANEL }, line: { color: PANEL }, objectName: "panel" });
  const top = 1.55, bottom = 3.95;
  const head = (x, n, t) => text(s, [
    { text: n + "  ", options: { color: C.accent1, italic: true } },
    { text: t, options: { color: INK } },
  ], { x, y: top, w: 2.5, h: 0.3, fontSize: 14, fontFace: SERIF });
  head(L, "i", "Case summary");
  arabic(s, "... دعاوى العقارات وإيجاراتها لا تعد عملا تجاريا وفق نص المادة الثالثة من نظام المحكمة التجارية - مؤدى ذلك: عدم اختصاص ديوان المظالم ولائيا بنظر الدعوى.",
    { x: L, y: top + 0.5, w: 2.3, h: 1.4, fontSize: 14 });
  caption(s, "up to 256 tokens", { x: L, y: bottom - 0.25, w: 2.3, h: 0.25 });
  vrule(s, 3.15, top, bottom - top);
  head(3.4, "ii", "Encoder");
  serif(s, "AraBERT", { x: 3.4, y: top + 0.5, w: 2.1, h: 0.5, fontSize: 26 });
  text(s, "Arabic BERT (Antoun et al., 2020), fine-tuned on the silver set, with one output per keyphrase.",
    { x: 3.4, y: top + 1.1, w: 2.0, h: 0.9, fontSize: 12, color: SUB });
  caption(s, "bert-base-arabertv02", { x: 3.4, y: bottom - 0.25, w: 2.1, h: 0.25 });
  head(5.95, "iii", "Score per keyphrase");
  const rows = [["اختصاص", 0.998, 1], ["اختصاص ولائي", 0.996, 1], ["دعاوي العقارات وايجاراتها", 0.948, 1],
    ["عمل غير تجاري", 0.063, 0], ["عقار", 0.036, 0]];
  rows.forEach(([k, p, hit], i) => {
    const y = top + 0.5 + i * 0.31;
    arabic(s, k, { x: 7.25, y, w: R - 7.25, h: 0.28, fontSize: 13, valign: "middle", color: hit ? C.accent1 : INK, bold: !!hit });
    rule(s, 5.95, y + 0.14, 0.75, { color: C.accent4, width: 3 });
    rule(s, 5.95, y + 0.14, Math.max(0.75 * p, 0.03), { color: hit ? C.accent1 : C.accent5, width: 3 });
    text(s, p.toFixed(3), { x: 6.78, y, w: 0.5, h: 0.28, fontSize: 10, color: C.accent2, valign: "middle" });
  });
  caption(s, "Real scores for test case alcd_2920. Highlighted: the editor chose it too.", { x: 5.95, y: bottom - 0.25, w: 3.45, h: 0.25 });
  rule(s, L, 4.25, W);
  // where the 926 classes come from, and the ceiling they set
  const funnel = [["13,160", "different keyphrases in the training data"], ["926", "used at least 5 times: enough examples to learn, so these are the classes"],
    ["54%", "of the test answers are among the 926. The rest no classifier can output"]];
  funnel.forEach(([n, t], i) => {
    const x = L + i * 2.95;
    if (i) text(s, "→", { x: x - 0.42, y: 4.4, w: 0.3, h: 0.5, fontSize: 18, color: C.accent5, valign: "middle", align: "center" });
    serif(s, n, { x, y: 4.4, w: 1.2, h: 0.5, fontSize: 26, color: i === 2 ? C.accent1 : INK, valign: "middle" });
    text(s, t, { x: x + (n.length > 3 ? 1.15 : 0.8), y: 4.4, w: (n.length > 3 ? 1.35 : 1.7), h: 0.6, fontSize: 10, color: SUB, valign: "middle" });
  });
  s.addNotes("The summary goes into AraBERT. On top sits one output per keyphrase in the vocabulary, 926 of them, each a probability. We return the top five. The scores are the model's real output for that test case: its top three are exactly the editor's three. Along the bottom: the training data has 13,160 different keyphrases, but only 926 are used at least five times, enough to learn from, so those are the classes. Only 54% of the test answers are among them; the rest no classifier can produce, which is the ceiling Phase 2 attacks with generation. The design follows Chalkidis et al. (2019) for EU legislation.");
}

// ---------- 5. results ----------
{
  pres.addSection({ title: "Results" });
  const s = pres.addSlide({ masterName: "Page", sectionTitle: "Results" });
  s.addText("LLM labels helped, paraphrases didn't", { placeholder: "title" });
  // ruled table
  const cols = [[L, 1.4, "Training set", "left"], [2.0, 0.9, "Cases", "right"], [2.95, 0.8, "Labels", "right"],
    [3.8, 0.8, "F1@5", "right"], [4.65, 0.85, "Overlap", "right"]];
  const data = [["gold", "2,171", "280", "36.5", "40.7"], ["silver", "9,556", "926", "38.1", "43.4"],
    ["augmented", "19,112", "1,728", "36.2", "42.9"]];
  rule(s, L, 1.5, 4.9, { color: INK, width: 1.25 });
  cols.forEach(([x, w, t, a]) => text(s, t, { x, y: 1.58, w, h: 0.3, fontSize: 11, color: C.accent2, align: a }));
  rule(s, L, 1.93, 4.9, { color: INK, width: 0.75 });
  data.forEach((row, r) => {
    const y = 2.03 + r * 0.42, win = row[0] === "silver";
    row.forEach((v, c) => {
      const [x, w, , a] = cols[c];
      (c === 0 ? serif : text)(s, v, { x, y, w, h: 0.34, fontSize: c === 0 ? 16 : 14, align: a, valign: "middle",
        italic: c === 0 && win, bold: win && c >= 3, color: win ? C.accent1 : INK });
    });
  });
  rule(s, L, 3.33, 4.9, { color: INK, width: 1.25 });
  caption(s, "Test set, 467 cases. F1@5: exact match. Overlap: credit for shared words.", { x: L, y: 3.42, w: 4.9, h: 0.25 });

  // forest plot of paired differences
  s.addShape(pres.shapes.RECTANGLE, { x: 5.85, y: 1.3, w: 4.15, h: 2.55, fill: { color: PANEL }, line: { color: PANEL }, objectName: "panel" });
  const px = 6.2, pw = 3.1, lo = -4, hi = 4, X = (v) => px + ((v - lo) / (hi - lo)) * pw;
  serif(s, "Difference in F1@5, 95% CI", { x: px - 0.05, y: 1.55, w: 3.3, h: 0.3, fontSize: 13 });
  vrule(s, X(0), 1.95, 1.35, { color: C.accent5, dash: "dash" });
  const diffs = [["silver − gold", 1.59, 0.49, 2.72, true], ["augmented − silver", -1.85, -2.96, -0.77, false]];
  diffs.forEach(([name, m, a, b, win], i) => {
    const y = 2.42 + i * 0.55, col = win ? C.accent1 : INK;
    text(s, name, { x: px - 0.05, y: y - 0.42, w: 2.5, h: 0.25, fontSize: 11, color: SUB });
    rule(s, X(a), y, X(b) - X(a), { color: col, width: 2 });
    s.addShape(pres.shapes.OVAL, { x: X(m) - 0.07, y: y - 0.07, w: 0.14, h: 0.14, fill: { color: col }, line: { color: col } });
    serif(s, (m > 0 ? "+" : "−") + Math.abs(m).toFixed(1), { x: win ? X(b) + 0.08 : X(a) - 0.55, y: y - 0.14, w: 0.5, h: 0.28,
      fontSize: 13, bold: true, color: col, valign: "middle", align: win ? "left" : "right" });
  });
  [-4, 0, 4].forEach((v) => text(s, (v > 0 ? "+" : v < 0 ? "−" : "") + Math.abs(v), { x: X(v) - 0.25, y: 3.32, w: 0.5, h: 0.2,
    fontSize: 9, color: C.accent2, align: "center" }));
  caption(s, "Paired bootstrap, 2,000 resamples.", { x: px - 0.05, y: 3.55, w: 3.3, h: 0.25 });

  rule(s, L, 4.0, W);
  const note = (x, head, body, col) => text(s, [
    { text: head + " ", options: { fontFace: SERIF, italic: true, bold: true, color: col } },
    { text: body, options: { color: SUB } },
  ], { x, y: 4.13, w: 4.2, h: 0.9, fontSize: 12 });
  note(L, "Silver wins.", "7,385 LLM-labelled cases raise every score, and the model beats the LLM that labelled them (38.7 vs 35.4 on validation).", C.accent1);
  note(5.2, "Paraphrases hurt.", "Copies double the keyphrase counts, so the label list grows from 926 to 1,728, most with only 3–4 real examples.", INK);
  s.addNotes("Silver is best on both measures. The paired bootstrap interval for silver minus gold stays above zero, so the gain isn't luck in the test sample. Paraphrases hurt exact F1 because of how the vocabulary is built from counts.");
}

// ---------- 6. examples ----------
{
  pres.addSection({ title: "Examples" });
  const s = pres.addSlide({ masterName: "Page", sectionTitle: "Examples" });
  s.addText("Two cases the model never saw", { placeholder: "title" });
  const row = (y, label, score, list, last) => {
    serif(s, label, { x: L, y, w: 1.9, h: 0.38, fontSize: 13, italic: true, valign: "middle", color: SUB });
    if (score) text(s, score, { x: 2.35, y, w: 0.6, h: 0.38, fontSize: 11, valign: "middle", color: C.accent2 });
    arabic(s, list, { x: 3.0, y, w: R - 3.0, h: 0.38, valign: "middle" });
    if (!last) rule(s, L, y + 0.43, W, { color: C.accent4 });
  };
  caption(s, "alcd_2030  ·  a claim already decided by an earlier ruling", { x: L, y: 1.45, w: W, h: 0.25, color: SUB });
  row(1.78, "Editor", "", kp([["دعوي"], ["حجية الامر المقضي"], ["سبق الفصل في الدعوي"]], 14));
  row(2.24, "Trained on gold", "1 of 3", kp([["دعوي", 1], ["شروط قبول دعوي الالغاء"], ["رفع الدعوي قبل الاوان"], ["تعويض"], ["قرار اداري"]], 14));
  row(2.70, "Trained on silver", "3 of 3", kp([["دعوي", 1], ["سبق الفصل في الدعوي", 1], ["حجية الامر المقضي", 1], ["تعويض"], ["اختصاص"]], 14), true);
  s.addShape(pres.shapes.RECTANGLE, { x: 0, y: 3.3, w: 10, h: 1.75, fill: { color: PANEL }, line: { color: PANEL }, objectName: "panel" });
  caption(s, "alcd_530  ·  a miss", { x: L, y: 3.45, w: W, h: 0.25, color: SUB });
  row(3.78, "Editor", "", [{ text: "الضرر الاحتمالي", options: { fontSize: 14, color: C.accent5, italic: true } }]);
  row(4.24, "Trained on silver", "0 of 1", kp([["تعويض"], ["عقد"], ["عقد اشغال عامة"], ["انتفاء الضرر"], ["رفض الدعوي"]], 14), true);
  footnote(s, "The editor's keyphrase in the second case is not among the 926 labels, so no assignment model can output it. 46% of test keyphrases are like this. Unedited model output; highlighted keyphrases match the editor.");
  s.addNotes("Real predictions on test cases, unedited. Highlighted keyphrases are ones the editor chose too. On the first case the silver model finds all three editor keyphrases; the gold-only model finds one. The second case shows the limit of assignment: the right answer is not in the list. That is what Phase 2 is for.");
}

// ---------- 7. literature ----------
{
  pres.addSection({ title: "Literature" });
  const s = pres.addSlide({ masterName: "Page", sectionTitle: "Literature" });
  s.addText("Twelve papers, four questions", { placeholder: "title" });
  const cells = [
    ["Where do labelled Arabic legal cases come from?", "Zarbah 2026 (ALCD) · Sayed 2025 (BoG) · Al-Qurishi 2022 (AraLegal-BERT)",
      "Both datasets come from one court, so they can be merged."],
    ["Extract keyphrases, or assign them?", "Meng 2017 · Chalkidis 2019 · Helmy 2018 · Alharbi 2022",
      "Most are absent from the text: assign now, generate next."],
    ["Which Arabic model?", "Antoun 2020 (AraBERT) · Nagoudi 2022 (AraT5)", "AraBERT for Phase 1, AraT5 for Phase 2."],
    ["Can an LLM stand in for annotators?", "Wang 2021 · Gilardi 2023 · Dai 2023 (AugGPT)",
      "LLM labels: confirmed here. Paraphrasing: not confirmed."],
  ];
  cells.forEach(([q, papers, take], i) => {
    const x = L + (i % 2) * 4.5, y = 1.5 + Math.floor(i / 2) * 1.8, w = 4.3;
    rule(s, x, y, w, { color: INK, width: 1 });
    serif(s, String(i + 1), { x, y: y + 0.12, w: 0.5, h: 0.6, fontSize: 34, color: C.accent1 });
    serif(s, q, { x: x + 0.6, y: y + 0.15, w: w - 0.6, h: 0.55, fontSize: 15 });
    text(s, papers, { x: x + 0.6, y: y + 0.72, w: w - 0.6, h: 0.42, fontSize: 10, color: C.accent2 });
    serif(s, take, { x: x + 0.6, y: y + 1.15, w: w - 0.6, h: 0.42, fontSize: 12, italic: true, color: SUB });
  });
  s.addNotes("Twelve papers in four groups, each answering one design question. The closest prior work is Chalkidis et al.: legal documents tagged from a controlled vocabulary, solved with BERT. Our results confirm the LLM-labelling papers; paraphrasing did not help here, unlike AugGPT, which tested short-sentence classification.");
}

// ---------- 8. plan ----------
{
  pres.addSection({ title: "Plan" });
  const s = pres.addSlide({ masterName: "Cover", sectionTitle: "Plan" });
  serif(s, "Arabic legal keyphrases  ·  Phase 1", { x: L, y: 0.22, w: 5, h: 0.25, fontSize: 9, italic: true, color: C.accent5 });
  serif(s, "What comes next", { x: L, y: 0.55, w: W, h: 0.75, fontSize: 32, color: INK, valign: "middle" });
  rule(s, L, 1.85, W, { color: C.accent3 });
  const phases = [
    ["Phase 1  ·  done", "Data and a first model", "10,489 cleaned cases\nLLM labels, checked against editors\nAraBERT on silver: F1@5 38.1", true],
    ["Phase 2  ·  next", "Better models", "AraT5 writes keyphrases, reaching the 46% outside the list\nMore choices: merge synonyms, try a cut-off of 3\nRe-test paraphrases, keeping the list at 926\nError analysis\nGoal: beat 38.1 / 43.4", false],
    ["Phase 3  ·  last", "Demo and report", "Tag a case; search cases by keyphrase\nFinal evaluation and report", false],
  ];
  s.addShape(pres.shapes.RECTANGLE, { x: L - 0.25, y: 2.0, w: 2.95, h: 2.35, fill: { color: PANEL }, line: { color: PANEL }, objectName: "done panel" });
  phases.forEach(([label, head, items, done], i) => {
    const x = L + i * 3.0 + (i ? 0.1 : 0);
    s.addShape(pres.shapes.OVAL, { x, y: 1.76, w: 0.18, h: 0.18, fill: { color: done ? C.accent1 : BG },
      line: { color: done ? C.accent1 : C.accent5, width: 1.25 } });
    serif(s, label, { x, y: 2.15, w: 2.7, h: 0.25, fontSize: 11, italic: true, color: done ? C.accent1 : C.accent5 });
    serif(s, head, { x, y: 2.45, w: 2.7, h: 0.45, fontSize: 19, color: INK });
    text(s, items, { x, y: 3.0, w: 2.6, h: 1.7, fontSize: 12, color: SUB, paraSpaceAfter: 4 });
  });
  text(s, [
    { text: "Known limits, fixed in Phase 2. ", options: { fontFace: SERIF, italic: true, color: INK } },
    { text: "14 test cases (3%) have text fragments as keyphrases (without them the ranking is the same); one training seed; silver stopped at the 25-epoch cap.",
      options: { color: C.accent5 } },
  ], { x: L, y: 4.9, w: W, h: 0.55, fontSize: 11 });
  s.addNotes("Phase 1 is done: data, labels, a trained model and an evaluation. Phase 2 adds AraT5, which writes keyphrases instead of choosing them, to reach the 46% outside the list, plus more choices for the classifier: merging keyphrases that mean the same thing, testing a cut-off of 3 instead of 5, and labelling more cases with the LLM. We also re-test paraphrasing with the label list fixed at silver's 926, so the copies cannot inflate it; that tells us whether paraphrases help once the counting effect is removed. Plus error analysis. Phase 3 is the demo and the final report. We also list what we know is imperfect.");
}

(async () => {
  const out = path.join(__dirname, "phase1.pptx");
  await pres.writeFile({ fileName: out });
  await applyTheme(out, THEME);
  console.log(out);
})();
