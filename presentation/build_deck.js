// Builds presentation/Accident_Blackspots_Case3.pptx (15 slides).
//   cd presentation && npm install && node build_deck.js
// Every number on the slides comes from outputs/ (see README "Results").
const path = require("path");
const pptxgen = require("pptxgenjs");

const ROOT = path.resolve(__dirname, "..");
const fig = (p) => path.join(ROOT, "outputs", p);

// colours: asphalt, road-sign amber, warning red
const C = {
  ink: "1F2328", slate: "4A5562", muted: "6B7682", light: "EEF1F4", white: "FFFFFF",
  amber: "F2A900", amberDark: "B97F00", red: "C8102E", raw: "8A96A3",
  s1: "2B6CB0", s2: "D9822B", s3: "4C9F70",
};
const HEAD = "Arial";
const BODY = "Calibri";

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; // 13.33 x 7.5 in
pres.title = "Which accident blackspots should California fix first?";
pres.theme = { headFontFace: HEAD, bodyFontFace: BODY };

// ---------------------------------------------------------------- layouts
pres.defineSlideMaster({
  title: "DARK",
  background: { color: C.ink },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.8, y: 2.0, w: 11.7, h: 1.9,
        fontFace: HEAD, fontSize: 40, bold: true, color: C.white, valign: "bottom", align: "left" }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: 0.8, y: 4.1, w: 11.7, h: 1.6,
        fontFace: BODY, fontSize: 20, color: "C9D1D9", valign: "top" }, text: "" } },
  ],
});
pres.defineSlideMaster({
  title: "DARK_TOP",
  background: { color: C.ink },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.8, y: 0.8, w: 11.7, h: 1.2,
        fontFace: HEAD, fontSize: 40, bold: true, color: C.white, valign: "middle", align: "left" }, text: "" } },
  ],
});
pres.defineSlideMaster({
  title: "CONTENT",
  background: { color: C.white },
  margin: [0.5, 0.6, 0.6, 0.6],
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.35, w: 12.1, h: 0.85,
        fontFace: HEAD, fontSize: 30, bold: true, color: C.ink, valign: "middle", align: "left" }, text: "" } },
    { text: { text: "Accident blackspots  |  US Accidents, California 2016-2021",
        options: { x: 0.6, y: 7.05, w: 8, h: 0.3, fontFace: BODY, fontSize: 10, color: C.muted, margin: 0 } } },
  ],
  slideNumber: { x: 12.3, y: 7.05, w: 0.5, h: 0.3, fontFace: BODY, fontSize: 10, color: C.muted, align: "right" },
});

// ---------------------------------------------------------------- helpers
const txt = (slide, text, o) => slide.addText(text, { isTextBox: true, fontFace: BODY, fontSize: 16,
  color: C.ink, margin: 0, valign: "top", ...o });

function card(slide, x, y, w, h, name) {
  slide.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.08,
    fill: { color: C.light }, line: { color: C.light }, objectName: name });
}

function badge(slide, x, y, label, colour = C.amber) {
  slide.addShape(pres.shapes.OVAL, { x, y, w: 0.5, h: 0.5, fill: { color: colour }, line: { color: colour } });
  txt(slide, label, { x, y, w: 0.5, h: 0.5, fontSize: 16, bold: true, color: C.ink, align: "center",
    valign: "middle", fontFace: HEAD });
}

function stat(slide, x, y, w, big, label, colour = C.ink) {
  txt(slide, big, { x, y, w, h: 0.95, fontSize: 48, bold: true, color: colour, fontFace: HEAD, valign: "bottom" });
  txt(slide, label, { x, y: y + 1.0, w, h: 0.9, fontSize: 14, color: C.slate });
}

function bullets(slide, items, o) {
  // items are strings or { text, bold }. Careful: "abc".bold is a (legacy)
  // String method, so check the type instead of reading t.bold directly.
  const runs = items.map((t, i) => {
    const item = typeof t === "string" ? { text: t, bold: false } : t;
    return { text: item.text, options: { bullet: { indent: 18 }, breakLine: i < items.length - 1, bold: item.bold } };
  });
  slide.addText(runs, { isTextBox: true, fontFace: BODY, fontSize: 16, color: C.ink, margin: 0,
    valign: "top", paraSpaceAfter: 8, ...o });
}

function chartStyle(extra) {
  return {
    catAxisLabelColor: C.slate, valAxisLabelColor: C.slate, catAxisLabelFontFace: BODY,
    valAxisLabelFontFace: BODY, catAxisLabelFontSize: 12, valAxisLabelFontSize: 11,
    dataLabelFontFace: BODY, dataLabelFontSize: 11, dataLabelColor: C.ink,
    legendFontFace: BODY, legendFontSize: 12, legendColor: C.slate,
    titleFontFace: BODY, titleFontSize: 14, titleColor: C.ink,
    valGridLine: { color: "DDE2E7", size: 0.5 }, catGridLine: { style: "none" },
    ...extra,
  };
}

const content = (title, section) => {
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: section });
  s.addText(title, { placeholder: "title" });
  return s;
};

// ================================================================ 1 title
pres.addSection({ title: "Question" });
let s = pres.addSlide({ masterName: "DARK", sectionTitle: "Question" });
s.addText("Which accident blackspots should California fix first?", { placeholder: "title" });
s.addText("A road authority can redesign 50 locations. I ranked 74,607 California road sites with "
  + "Empirical Bayes on 2016-2019 crashes, then checked which ranking really had more crashes in 2020-2021.",
  { placeholder: "body" });
s.addShape(pres.shapes.OVAL, { x: 0.8, y: 1.15, w: 0.6, h: 0.6, fill: { color: C.amber }, line: { color: C.amber } });
txt(s, "Muskan Agrawal", { x: 1.6, y: 1.05, w: 8, h: 0.42, fontSize: 20, bold: true, color: C.white,
  fontFace: HEAD, valign: "middle" });
txt(s, "2023kucp1005@iiitkota.ac.in  |  Case 3, AI/ML case study", { x: 1.6, y: 1.47, w: 8, h: 0.35,
  fontSize: 15, color: C.raw, valign: "middle" });
const facts = [
  ["STATE", "California (assumed: none was assigned)"],
  ["DATA", "US Accidents, Kaggle: 1.62 million crashes"],
  ["METHOD", "Empirical Bayes vs raw count, tested on 2020-21"],
];
facts.forEach(([label, value], i) => {
  const x = 0.8 + i * 3.95;
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y: 5.75, w: 3.75, h: 1.05, rectRadius: 0.08,
    fill: { color: "2C333B" }, line: { color: "2C333B" }, objectName: "fact " + label });
  txt(s, label, { x: x + 0.25, y: 5.88, w: 3.3, h: 0.3, fontSize: 12, bold: true, color: C.amber });
  txt(s, value, { x: x + 0.25, y: 6.2, w: 3.3, h: 0.5, fontSize: 14, color: C.white });
});
s.addNotes("Problem: a road authority can redesign 50 locations. Which 50? I used US Accidents for California, "
  + "ranked sites on 2016-2019 with Empirical Bayes, and tested the ranking on 2020-2021. "
  + "State is a working assumption (CA) because none was assigned.");

// ================================================================ 2 answer up front
s = content("At a glance: all 5 tasks", "Question");
const glance = [
  ["33 / 50", "sites in both the EB and the raw-count top 50", C.ink],
  ["+7%", "more major crashes in 2020-21 at the EB top 50", C.amberDark],
  ["-17%", "fewer crashes overall (-8% when matched by location)", C.red],
];
glance.forEach(([big, label, colour], i) => {
  const x = 0.6 + i * 4.1;
  txt(s, big, { x, y: 1.2, w: 3.9, h: 0.75, fontSize: 40, bold: true, color: colour, fontFace: HEAD, valign: "bottom" });
  txt(s, label, { x, y: 2.0, w: 3.9, h: 0.5, fontSize: 14, color: C.slate });
});
const hdr = (t) => ({ text: t, options: { bold: true, color: C.white, fill: { color: C.slate } } });
s.addTable([
  [hdr("Task"), hdr("What I did"), hdr("Result")],
  ["1  Sites + map", "1.62M crashes → 74,607 sites; 76 m / 150 m / 500 m rules", "Top-50 map (slide 10)"],
  ["2  Expected crashes", "Poisson vs NB on 2016-19; no volume → compare similar sites", "NB used (Poisson dispersion 26-92)"],
  ["3  EB ranking", "EB = w·expected + (1−w)·observed; excess, major × 3", "33 of 50 shared with raw count"],
  ["4  Prove it (2020-21)", "Both top 50s tested on 2020-21; bootstrap; source changes", "Raw wins total, EB wins major"],
  ["5  India design", "500 m chainage, toll traffic interpolated, fatal + grievous", "Written design (slide 14)"],
], { x: 0.6, y: 2.75, w: 12.1, colW: [2.3, 6.1, 3.7], fontFace: BODY, fontSize: 14, color: C.ink,
  border: { type: "solid", pt: 0.5, color: "D5DBE1" }, rowH: 0.6, valign: "middle", objectName: "task table" });
s.addNotes("One-minute summary. EB was not better at predicting total crashes; it was better at major crashes. "
  + "The biggest effect was a change in the data: after 2019 one source halved, another tripled, and a source renamed "
  + "some roads. Recommendation: fix the 33 sites both lists agree on first, then use EB for the rest after a "
  + "data-continuity check.");

// ================================================================ 3 data
pres.addSection({ title: "Data and method" });
s = content("Data: 1.62 million California crashes, two reporting sources", "Data and method");
s.addChart(pres.charts.BAR, [
  { name: "Source1", labels: ["2016", "2017", "2018", "2019", "2020", "2021"], values: [34032, 35400, 34806, 106714, 183679, 231206] },
  { name: "Source2", labels: ["2016", "2017", "2018", "2019", "2020", "2021"], values: [105852, 113907, 116178, 89452, 57287, 70802] },
  { name: "Source3", labels: ["2016", "2017", "2018", "2019", "2020", "2021"], values: [38, 2781, 4997, 15317, 16968, 5587] },
], chartStyle({ x: 0.6, y: 1.4, w: 7.4, h: 5.4, barDir: "col", barGrouping: "stacked",
  chartColors: [C.s1, C.s2, C.s3], showLegend: true, legendPos: "t", showTitle: true,
  title: "Crashes per year by reporting source (after cleaning)", valAxisLabelFormatCode: "#,##0",
  objectName: "crashes by source" }));
card(s, 8.4, 1.4, 4.3, 5.4, "data facts");
txt(s, "Ranking period", { x: 8.7, y: 1.6, w: 3.8, h: 0.35, fontSize: 14, bold: true, color: C.slate });
txt(s, "2016-03-22 to 2019-12-31\n659,474 crashes (3.78 years)", { x: 8.7, y: 1.95, w: 3.8, h: 0.8, fontSize: 15 });
txt(s, "Test period (never used to rank)", { x: 8.7, y: 2.9, w: 3.8, h: 0.35, fontSize: 14, bold: true, color: C.slate });
txt(s, "2020-01-01 to 2021-12-31\n565,529 crashes", { x: 8.7, y: 3.25, w: 3.8, h: 0.8, fontSize: 15 });
txt(s, "Watch out", { x: 8.7, y: 4.2, w: 3.8, h: 0.35, fontSize: 14, bold: true, color: C.red });
txt(s, "Source2 records far more severity 3-4. Source1's severity 3-4 share falls from 19% (2018) to 0.4% (2021). "
  + "Severity = delay, not injury.", { x: 8.7, y: 4.55, w: 3.8, h: 2.0, fontSize: 14 });
s.addNotes("1,741,433 CA rows; 116,929 near-duplicates removed (same minute, same point, almost all one source). "
  + "The source shift in 2019 is the most important fact about this dataset; it comes back in the evaluation.");

// ================================================================ 4 RTM / EB idea
s = content("Why not just count crashes? Regression to the mean", "Data and method");
s.addChart(pres.charts.BAR, [
  { name: "observed 2018-19", labels: ["1", "2", "3", "4-5", "6-10"], values: [3.62, 4.87, 7.09, 8.76, 12.22] },
  { name: "raw count says", labels: ["1", "2", "3", "4-5", "6-10"], values: [1.18, 2.35, 3.53, 5.26, 9.19] },
  { name: "EB says", labels: ["1", "2", "3", "4-5", "6-10"], values: [4.21, 5.38, 6.43, 7.93, 11.36] },
], chartStyle({ x: 0.6, y: 1.4, w: 7.4, h: 5.4, barDir: "col", barGrouping: "clustered",
  chartColors: ["4A5562", C.raw, C.amber], showLegend: true, legendPos: "t", showTitle: true,
  title: "Interchanges: crashes in 2018-19, by crashes in 2016-17", showValue: true,
  dataLabelPosition: "outEnd", dataLabelFormatCode: "0.0", catAxisTitle: "crashes 2016-03 to 2017",
  showCatAxisTitle: true, catAxisTitleFontSize: 12, catAxisTitleColor: C.slate, objectName: "rtm chart" }));
card(s, 8.4, 1.4, 4.3, 5.4, "eb formula");
txt(s, "Empirical Bayes", { x: 8.7, y: 1.6, w: 3.8, h: 0.4, fontSize: 18, bold: true, fontFace: HEAD });
txt(s, "EB = w · μ + (1 − w) · K\nw = 1 / (1 + α μ)", { x: 8.7, y: 2.1, w: 3.8, h: 0.9, fontSize: 20, bold: true,
  color: C.amberDark, fontFace: "Cambria" });
bullets(s, [
  "K: the site's own crash count",
  "μ: expected for similar sites (NB model)",
  "α: how much sites really differ",
  "Little data → trust μ; lots of data → trust K",
], { x: 8.7, y: 3.2, w: 3.8, h: 2.0, fontSize: 15 });
txt(s, "Checked on 2016-19 only: no test data used.", { x: 8.7, y: 5.9, w: 3.8, h: 0.7, fontSize: 13, color: C.slate, italic: true });
s.addNotes("Sites that look quiet in one period have more crashes in the next, busy ones fewer. The raw count is "
  + "too extreme at both ends; EB pulls each site towards what similar sites have. This split check (2016-17 predicts "
  + "2018-19) is inside the ranking period, so there is no leakage.");

// ================================================================ 5 sites
s = content("Step 1: turning 1.6M crash points into 74,607 sites", "Data and method");
const steps = [
  ["1", "Intersections", "Street crashes flagged junction / signal / stop, grouped within 76 m (HSM 250 ft)"],
  ["2", "Interchanges", "Freeway crashes flagged the same way, within 150 m (ramps spread further)"],
  ["3", "Road stretches", "Everything else: 500 m grid cells, street name + cell, or freeway cell"],
  ["4", "Grade separation", "A crash on a freeway bridge never joins the street junction below"],
];
steps.forEach(([n, head, body], i) => {
  const y = 1.5 + i * 1.3;
  badge(s, 0.6, y, n);
  txt(s, head, { x: 1.3, y, w: 5.6, h: 0.4, fontSize: 17, bold: true, fontFace: HEAD });
  txt(s, body, { x: 1.3, y: y + 0.42, w: 5.6, h: 0.8, fontSize: 14, color: C.slate });
});
s.addChart(pres.charts.BAR, [
  { name: "share of crashes", labels: ["interchange (6,269)", "freeway stretch (14,469)", "street stretch (39,345)", "intersection (14,524)"],
    values: [41.1, 26.0, 18.8, 14.1] },
], chartStyle({ x: 7.3, y: 1.4, w: 5.4, h: 3.8, barDir: "bar", chartColors: [C.amber], showLegend: false,
  showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0.0\"%\"", showTitle: true,
  title: "Share of 2016-19 crashes by site type (sites)", valAxisHidden: true, valGridLine: { style: "none" },
  catAxisOrientation: "maxMin", objectName: "site types" }));
txt(s, "Leader clustering, not DBSCAN: DBSCAN chains crashes along a freeway into clusters many km long. "
  + "Sites are built from 2016-19 only, then frozen; 81.3% of 2020-21 crashes land on one.",
  { x: 7.3, y: 5.4, w: 5.4, h: 1.4, fontSize: 14, color: C.slate });
s.addNotes("Problems found on the real data: freeway names have aliases (I-5 = Golden State Fwy), which split one "
  + "road into two sites, so freeway stretches are keyed by location. Changing the radii moves the site count by at most 11%.");

// ================================================================ 6 poisson vs nb
s = content("Step 2: Poisson is far too narrow; negative binomial fits", "Data and method");
s.addChart(pres.charts.BAR, [
  { name: "Poisson", labels: ["interchange", "intersection", "freeway stretch", "street stretch"], values: [92.0, 25.6, 64.9, 31.3] },
  { name: "Negative binomial", labels: ["interchange", "intersection", "freeway stretch", "street stretch"], values: [4.0, 3.1, 3.2, 7.0] },
], chartStyle({ x: 0.6, y: 1.4, w: 7.4, h: 5.4, barDir: "col", barGrouping: "clustered",
  chartColors: [C.raw, C.amber], showLegend: true, legendPos: "t", showValue: true, dataLabelPosition: "outEnd",
  dataLabelFormatCode: "0.0", showTitle: true, title: "Pearson dispersion (1 = model spread matches the data)",
  objectName: "dispersion chart" }));
card(s, 8.4, 1.4, 4.3, 5.4, "model facts");
bullets(s, [
  "One row per site, offset log(3.78 years), one model per site type",
  "Only site attributes: type, road class, signal / stop / crossing / junction shares",
  "LR test of α = 0: p < 0.0001 for every type",
  "NB also wins on 20% of sites held out",
  { text: "No traffic volume in the data: none is invented. Each site is compared with similar sites (type, road class as a stand-in for volume)", bold: true },
], { x: 8.7, y: 1.7, w: 3.8, h: 5.0, fontSize: 15 });
s.addNotes("Poisson assumes variance = mean. Between sites the variance is 30-90 times larger, so Poisson would make "
  + "EB trust the model far too much. Held-out log-likelihood per site improves e.g. from -24.8 to -4.7 at interchanges.");

// ================================================================ 7 truncation + alpha
s = content("Step 3: the textbook model broke, so α was tested", "Data and method");
s.addTable([
  [{ text: "site type", options: { bold: true, color: C.white, fill: { color: C.slate } } },
   { text: "truncated NB α", options: { bold: true, color: C.white, fill: { color: C.slate } } },
   { text: "ML α", options: { bold: true, color: C.white, fill: { color: C.slate } } },
   { text: "α used", options: { bold: true, color: C.ink, fill: { color: C.amber } } }],
  ["interchange", "1.45", "1.09", "0.26"],
  ["intersection", "~98,000 (broken)", "1.10", "1.25"],
  ["freeway stretch", "~3,400 (broken)", "1.78", "2.23"],
  ["street stretch", "fit fails", "1.00", "1000 (= raw count)"],
], { x: 0.6, y: 1.5, w: 7.4, colW: [2.0, 2.2, 1.3, 1.9], fontFace: BODY, fontSize: 15, color: C.ink,
  border: { type: "solid", pt: 0.5, color: "D5DBE1" }, rowH: 0.55, valign: "middle", objectName: "alpha table" });
txt(s, "α used = the value whose EB best predicts 2018-19 from 2016-17 (all inside the ranking period).",
  { x: 0.6, y: 4.5, w: 7.4, h: 0.7, fontSize: 14, color: C.slate, italic: true });
card(s, 8.4, 1.4, 4.3, 4.6, "why");
txt(s, "What went wrong", { x: 8.7, y: 1.6, w: 3.8, h: 0.4, fontSize: 18, bold: true, fontFace: HEAD });
bullets(s, [
  "Sites exist only because they had a crash, so no site has 0 crashes",
  "The correct (zero-truncated) NB runs off to α → ∞ on 3 of 4 types: the counts have a heavier tail than any NB",
  "So: μ from the ordinary NB, α checked on real regression to the mean",
  "Street stretches: shrinking made predictions worse, so EB = count",
], { x: 8.7, y: 2.1, w: 3.8, h: 3.8, fontSize: 14 });
s.addNotes("This was the hardest modelling decision. I fitted the theoretically correct model, it degenerated, "
  + "and rather than hiding that I used a check the data can answer: how much do sites really regress to the mean "
  + "between 2016-17 and 2018-19? Interchanges need more shrinkage than ML says; street stretches none.");

// ================================================================ 8 severity + score
s = content("Step 4: weighting severe crashes without breaking EB", "Data and method");
const flow = [
  ["EB total", "EB of the crash count\n(Gamma prior from the NB)"],
  ["EB major share", "Beta prior from a\nbeta-binomial model"],
  ["Split", "EB major = EB total × share\nEB minor = the rest"],
  ["Score", "excess minor\n+ 3 × excess major"],
];
flow.forEach(([head, body], i) => {
  const x = 0.6 + i * 3.1;
  card(s, x, 1.5, 2.8, 1.65, "flow " + head);
  txt(s, head, { x: x + 0.2, y: 1.65, w: 2.4, h: 0.45, fontSize: 18, bold: true, fontFace: HEAD, color: C.amberDark });
  txt(s, body, { x: x + 0.2, y: 2.2, w: 2.4, h: 0.85, fontSize: 14 });
  if (i < flow.length - 1) {
    s.addShape(pres.shapes.RIGHT_ARROW, { x: x + 2.83, y: 2.18, w: 0.24, h: 0.3, fill: { color: C.amber }, line: { color: C.amber } });
  }
});
txt(s, "Worked example", { x: 0.6, y: 3.55, w: 6, h: 0.4, fontSize: 18, bold: true, fontFace: HEAD });
txt(s, "μ = 4, α = 0.5, K = 10 (4 major), prior major share 0.2 worth m = 5 crashes\n"
  + "w = 1/(1 + 0.5·4) = 1/3     EB total = 1/3·4 + 2/3·10 = 8\n"
  + "major share = (5·0.2 + 4)/(5 + 10) = 1/3     EB major = 8/3 = 2.67\n"
  + "score = (5.33 − 3.2) + 3 × (2.67 − 0.8) = 7.73",
  { x: 0.6, y: 4.05, w: 7.7, h: 2.4, fontSize: 16, fontFace: "Cambria", color: C.ink, paraSpaceAfter: 8 });
card(s, 8.6, 3.55, 4.1, 2.65, "why not weighted");
txt(s, "Why not EB on a weighted count?", { x: 8.85, y: 3.7, w: 3.7, h: 0.45, fontSize: 15, bold: true });
txt(s, "minor + 3 × major is not a Poisson count, so EB's formula does not apply to it. "
  + "Separate minor/major models are biased, because sites are chosen on the total. "
  + "The Source2 share is a control in the major-share model.", { x: 8.85, y: 4.2, w: 3.7, h: 1.9, fontSize: 14, color: C.slate });
s.addNotes("The likelihood is Poisson(total) times Binomial(major given total). With independent Gamma and Beta "
  + "priors the posterior factorises, so EB major = EB total × posterior share is exact. Weights 1, 2, 3, 5 are tested.");

// ================================================================ 9 ranking
pres.addSection({ title: "Results" });
s = content("Result: the two top-50 lists share 33 sites", "Results");
s.addChart(pres.charts.BAR, [
  { name: "overlap", labels: ["raw count", "EB estimate only", "EB − expected, weight 1", "final (major × 3)"], values: [50, 48, 41, 33] },
], chartStyle({ x: 0.6, y: 1.4, w: 7.0, h: 5.4, barDir: "col", chartColors: [C.raw, C.raw, C.raw, C.amber],
  showLegend: false, showValue: true, dataLabelPosition: "outEnd", showTitle: true,
  title: "Sites shared with the raw-count top 50", valAxisMaxVal: 55, valAxisMinVal: 0, objectName: "overlap chart" }));
card(s, 8.0, 1.4, 4.7, 5.4, "what moves");
txt(s, "What moves the other 17", { x: 8.3, y: 1.6, w: 4.2, h: 0.4, fontSize: 18, bold: true, fontFace: HEAD });
bullets(s, [
  "Shrinkage barely matters at the top: these sites have hundreds of crashes, so EB trusts their counts (w ≤ 0.28)",
  "Comparing with similar sites moves 7: a boulevard with 400 crashes stands out more than a busy interchange",
  "Severity moves 8 more: sites with 600+ crashes but almost no severity 3-4 drop out",
  "Weights 2-5 give almost the same list (47 of 50)",
], { x: 8.3, y: 2.15, w: 4.2, h: 4.6, fontSize: 14 });
s.addNotes("Top 5 by EB: Bay Bridge approach / I-80, I-105 interchange in Paramount, I-605 & I-5 Downey, "
  + "I-105 & Harbor Fwy, CA-110 & I-10. Santa Cruz Hwy has 677 crashes but only 23 major, so it drops to rank 86.");

// ================================================================ 10 map
s = content("The top 50: 44 of them in the Los Angeles area", "Results");
s.addImage({ path: fig("figures/15_top50_map.png"), x: 1.65, y: 1.3, w: 10.03, h: 5.4,
  altText: "Map of the EB top 50 sites in California with a Los Angeles close-up", objectName: "top50 map" });
txt(s, "Interactive version with both lists and site details: outputs/maps/top50_map.html. Red rings: data warning (2019 drop).",
  { x: 0.6, y: 6.72, w: 12.1, h: 0.3, fontSize: 11, color: C.slate });
s.addNotes("Colours are site types. Squares are sites only the raw count picked. LA concentration is partly real "
  + "freeway traffic and partly Source2's heavy coverage of LA. Show the HTML map live if possible.");

// ================================================================ 11 evaluation
s = content("2020-21 test: more major crashes, fewer in total", "Results");
s.addChart(pres.charts.BAR, [
  { name: "EB (main)", labels: ["all crashes", "major crashes"], values: [4150, 1463] },
  { name: "raw count", labels: ["all crashes", "major crashes"], values: [4990, 1367] },
], chartStyle({ x: 0.6, y: 1.4, w: 7.4, h: 5.4, barDir: "col", barGrouping: "clustered",
  chartColors: [C.amber, C.raw], showLegend: true, legendPos: "t", showValue: true, dataLabelPosition: "outEnd",
  valAxisLabelFormatCode: "#,##0", dataLabelFormatCode: "#,##0", showTitle: true,
  title: "Crashes per year in 2020-21 at each top 50", objectName: "evaluation chart" }));
card(s, 8.4, 1.4, 4.3, 5.4, "tests");
txt(s, "Cheng & Washington tests", { x: 8.7, y: 1.6, w: 3.8, h: 0.4, fontSize: 17, bold: true, fontFace: HEAD });
s.addTable([
  ["", "EB", "raw"],
  ["site consistency (all)", "4,150", "4,990"],
  ["share of best possible", "71%", "86%"],
  ["method consistency", "22", "26"],
], { x: 8.7, y: 2.15, w: 3.8, colW: [1.9, 0.95, 0.95], fontFace: BODY, fontSize: 14, color: C.ink,
  border: { type: "solid", pt: 0.5, color: "C9D1D9" }, rowH: 0.42, objectName: "tests table" });
txt(s, "95% week-block bootstrap (2,000 runs):\nall: −839 a year (−985 to −702)\nmajor: +97 a year (+58 to +134)",
  { x: 8.7, y: 4.15, w: 3.8, h: 1.3, fontSize: 14 });
txt(s, "Matched by location, not road name: all −548 (−8%), major +263 a year",
  { x: 8.7, y: 5.55, w: 3.8, h: 1.1, fontSize: 14, color: C.slate, italic: true });
s.addNotes("This is the honest result and I did not tune anything after seeing it. Site consistency: crashes in "
  + "the test period at the sites each method picked. The bootstrap resamples whole weeks so weather and holidays stay together. "
  + "Even with weight 1 (no severity), EB is behind on total: -319 a year.");

// ================================================================ 12 why
s = content("Why: the data changed under the ranking", "Results");
s.addChart(pres.charts.BAR, [
  { name: "after / before", labels: ["Source1", "Source2", "Source3"], values: [2.88, 0.52, 1.69] },
], chartStyle({ x: 0.6, y: 1.4, w: 4.4, h: 4.2, barDir: "col", chartColors: [C.s1, C.s2, C.s3],
  showLegend: false, showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0.00\"x\"",
  showTitle: true, title: "Crashes a year, 2020-21 vs 2016-19", valAxisHidden: true, objectName: "source change" }));
// one label per year (at Q1), blanks for the other quarters
const q = [2016, 2017, 2018, 2019, 2020, 2021].flatMap((y) => [String(y), " ", "  ", "   "]);
s.addChart(pres.charts.BAR, [
  { name: "crashes", labels: q, values: [4, 45, 27, 29, 22, 26, 14, 27, 26, 31, 23, 18, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0] },
], chartStyle({ x: 5.3, y: 1.4, w: 7.4, h: 4.2, barDir: "col", chartColors: [C.red], showLegend: false,
  showTitle: true, title: "Manchester Ave, South Gate (EB rank 30): crashes per quarter",
  catAxisLabelRotate: 0, objectName: "manchester" }));
bullets(s, [
  "Both top 50s are mostly Source2 sites. Against each site's own source trend, both fall to ~0.8: same regression to the mean",
  "In 2019 Source2 renamed roads (Manchester Ave → Firestone Blvd, Whittier Blvd → I-605): crashes moved to other sites",
  { text: "Visible in 2016-19 already: 5 of the EB top 50 dropped below 25% of their usual rate in 2019, 0 of the raw top 50", bold: true },
], { x: 0.6, y: 5.75, w: 12.1, h: 1.25, fontSize: 14, paraSpaceAfter: 4 });
s.addNotes("Manchester Ave: Source2 logged about 100 crashes a year under that name in 2016-18; from 2019 both "
  + "sources call the same road Firestone Blvd (149 crashes in that cell in 2020-21). Street stretches are keyed "
  + "by name, so the crashes stopped matching. Counting by location instead of name, EB is still behind on total "
  + "(-8%) and ahead on major (+263 a year). The major advantage holds within one source (Source2: 0.70 vs 0.56).");

// ================================================================ 13 site sheets
s = content("Top 3 sites: one-page sheets", "Results");
const sheets = ["site_01_san_francisco_oakland_bay_brg_i_80.png", "site_02_i_105_glenn_anderson_fwy.png", "site_03_i_605_i_5.png"];
const sheetNotes = [
  "1  Bay Bridge approach / I-80: 325 a year, 72% tagged 'Stop' (toll plaza)",
  "2  I-105 interchange, Paramount: 197 a year, crossing road to confirm",
  "3  I-605 & I-5, Downey: 187 a year, 2019 at 39% of usual (Source2 drop)",
];
sheets.forEach((f, i) => {
  const x = 0.6 + i * 4.12;
  s.addImage({ path: fig("site_reports/" + f), x, y: 1.3, w: 3.6, h: 5.09,
    altText: "One-page site sheet " + (i + 1), objectName: "sheet " + (i + 1) });
  txt(s, sheetNotes[i], { x, y: 6.45, w: 3.85, h: 0.55, fontSize: 12, color: C.slate });
});
s.addNotes("Each sheet: site map with its real area, key numbers, crashes per quarter by source, hours, conditions "
  + "vs similar sites, and rule-based notes phrased as things to check on site - the data cannot say why crashes happen.");

// ================================================================ 14 india
pres.addSection({ title: "India and conclusion" });
s = content("Same method on an Indian highway (chainage + toll counts)", "India and conclusion");
const india = [
  ["Sites", "Fixed 500 m chainage segments per carriageway, junction zones, sliding window. Zero-crash segments exist, so the plain NB works"],
  ["Traffic", "AADT from toll plazas, interpolated with steps at major junctions; 7-day counts add two-wheelers (no toll). Rank 3 ways to test it"],
  ["Severity", "Rank on fatal + grievous (best recorded in India), same EB split; compare with the MoRTH black-spot rule"],
  ["Checks", "Chainage heaping and realignments, e-DAR rollout per police station, construction zones, plaza ±500 m as its own type"],
];
india.forEach(([head, body], i) => {
  const x = 0.6 + (i % 2) * 6.15;
  const y = 1.5 + Math.floor(i / 2) * 2.55;
  card(s, x, y, 5.95, 2.2, "india " + head);
  badge(s, x + 0.25, y + 0.25, String(i + 1));
  txt(s, head, { x: x + 0.95, y: y + 0.27, w: 4.8, h: 0.45, fontSize: 18, bold: true, fontFace: HEAD });
  txt(s, body, { x: x + 0.3, y: y + 0.9, w: 5.4, h: 1.2, fontSize: 16 });
});
s.addNotes("Full design in docs/india_highway_design.md. Each check comes from something that went wrong in the US "
  + "data: the source change becomes a police-station continuity check; the truncation problem disappears because "
  + "segments exist whether or not they had crashes.");

// ================================================================ 15 conclusion
s = pres.addSlide({ masterName: "DARK_TOP", sectionTitle: "India and conclusion" });
s.addText("What I would tell the road authority", { placeholder: "title" });
const recs = [
  ["Fix first", "the 33 sites both methods agree on: they stayed high in 2020-21"],
  ["Then", "use EB for the rest, after checking that each site's reports did not just stop"],
  ["Severity", "only with injury severity; here it is delay and depends on the source"],
  ["Limits", "no traffic volume, no road network, one state; alternative site sizes not re-run"],
];
recs.forEach(([head, body], i) => {
  const y = 2.35 + i * 0.9;
  s.addShape(pres.shapes.OVAL, { x: 0.8, y: y + 0.1, w: 0.4, h: 0.4, fill: { color: i < 3 ? C.amber : C.raw }, line: { color: C.ink } });
  txt(s, head, { x: 1.45, y, w: 1.8, h: 0.6, fontSize: 20, bold: true, color: C.white, fontFace: HEAD, valign: "middle" });
  txt(s, body, { x: 3.3, y, w: 9.2, h: 0.6, fontSize: 19, color: "C9D1D9", valign: "middle" });
});
// the assignment rules ask to state every data source and every AI tool used
[["Data source", "US Accidents (Moosavi et al.), Kaggle, CC BY-NC-SA 4.0; California records only"],
 ["AI tools", "Claude Code (Anthropic) helped write code, tests and documents; I reviewed, ran and checked each step"],
].forEach(([label, value], i) => {
  const y = 6.25 + i * 0.4;
  txt(s, label, { x: 0.8, y, w: 1.8, h: 0.35, fontSize: 14, bold: true, color: C.amber, valign: "middle" });
  txt(s, value, { x: 2.6, y, w: 10.0, h: 0.35, fontSize: 14, color: "C9D1D9", valign: "middle" });
});
s.addNotes("Close with the recommendation and the limits. Code: one command (run_pipeline.py), 73 tests including "
  + "an end-to-end run on synthetic data. AI disclosure: Claude Code drafted code and docs phase by phase; I reviewed and ran each phase.");

// pptxgenjs writes folder entries into the zip, which some cloud viewers
// (OneDrive, Teams) refuse; repack with files only.
async function repack(file) {
  const fs = require("fs");
  const JSZip = require("jszip");
  const src = await JSZip.loadAsync(fs.readFileSync(file));
  const out = new JSZip();
  for (const [name, entry] of Object.entries(src.files)) {
    if (!entry.dir) out.file(name, await entry.async("nodebuffer"), { createFolders: false });
  }
  fs.writeFileSync(file, await out.generateAsync({ type: "nodebuffer", compression: "DEFLATE" }));
}

// DECK_OUT lets you write elsewhere, e.g. while the deck is open in PowerPoint
const outFile = process.env.DECK_OUT || path.join(__dirname, "Accident_Blackspots_Case3.pptx");

// Windows locks a .pptx while PowerPoint or WPS has it open; say so plainly
// instead of failing with an EBUSY stack trace.
function checkNotOpen(file) {
  const fs = require("fs");
  if (!fs.existsSync(file)) return;
  try {
    fs.closeSync(fs.openSync(file, "r+"));
  } catch (e) {
    if (e.code === "EBUSY" || e.code === "EPERM") {
      console.error(`\n${path.basename(file)} is open in another program (PowerPoint, WPS Office, or a VS Code tab).`
        + "\nClose it there (for WPS also exit it from the system tray), then run this again.\n");
      process.exit(1);
    }
    throw e;
  }
}
checkNotOpen(outFile);
pres.writeFile({ fileName: outFile })
  .then(() => repack(outFile))
  .then(() => console.log("wrote " + outFile));
