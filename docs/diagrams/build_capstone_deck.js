// Builds the Group 8 capstone deck (Dubai Supply-Chain Disruption Copilot).
// Text: ASD-STE100 Simplified Technical English, full-sentence takeaway titles.
// Design: dark ink background (0B1D22), white text, grey A9BEC0, amber F3A847 for the key point,
// teal 3CC6B8 for code and citations.
// Fonts: each of ten fonts has one role (see F). Seven are free Google fonts (SIL OFL 1.1) that
// must be installed on the presenting computer, or embedded with PowerPoint's "Embed fonts" option.
// Motion: Morph between slides, plus quiet fade/float entrances that play automatically.
//
// Usage: node build_capstone_deck.js out.pptx
// Env:   SKILL (pptx skill dir, for apply_theme.js), VISUALS (web demo screenshots).
// Needs: pptxgenjs, jszip.
//
// The architecture diagram is masar-architecture.png, made with archify from
// masar-architecture.archify.json. The block diagram is drawn from the BLOCKS table below
// as editable shapes. Change the source and rebuild when the design changes.
const path = require("path");
const fs = require("fs");
const pptxgen = require("pptxgenjs");
const JSZip = require("jszip");
const { applyTheme } = require((process.env.SKILL || "/mnt/skills/public/pptx") + "/scripts/apply_theme.js");
const VISUALS = process.env.VISUALS || "/mnt/project-files/slide-visuals";

// kind: "code" = deterministic, unit-tested; "model" = Microsoft Foundry; "human" = person.
const BLOCKS = [
  ["Browser", [["Masar web workspace", "React 19, TypeScript, English and Arabic", "human"]]],
  ["API", [["FastAPI backend", "/api/decisions, /api/simulate, /api/chat", "code"], ["Decision records", "Snapshot, plan, reviews, PDF brief", "code"]]],
  ["Tools", [["Inventory risk", "Cover and shortage", "code"], ["Port alternatives", "Khalifa, Khor Fakkan, DWC", "code"], ["Tariff sensitivity", "Duty on CIF value", "code"], ["Supplier lookup", "Synthetic directory", "code"]]],
  ["Evidence", [["Retrieval", "Local BM25 or Azure AI Search", "code"], ["Injection screen", "Local, then Prompt Shields", "code"], ["Bounded planner", "Checks numbers and citations", "code"]]],
  ["Model and cloud", [["Microsoft Foundry", "Model and embeddings", "model"], ["Azure Container Apps", "GitHub Actions deploys", "code"], ["Application Insights", "Metadata-only spans", "code"], ["Planner approval", "Approve, hold or escalate", "human"]]],
];

const THEME = {
  name: "Masar Night", headFontFace: "Georgia", bodyFontFace: "Arial",
  // Dark deck: lt1 is the slide background and dk1 the text colour.
  colors: { dk1: "FFFFFF", lt1: "0B1D22", dk2: "A9BEC0", lt2: "21454E", accent1: "F3A847", accent2: "3CC6B8", accent3: "143038", accent4: "0E7C7B", accent5: "D9822B", accent6: "E6F2F1", hlink: "3CC6B8", folHlink: "A9BEC0" },
};
const HEX = THEME.colors;
const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE";
pres.theme = { headFontFace: "Georgia", bodyFontFace: "Arial" };
pres.title = "Dubai Supply-Chain Disruption Copilot";
pres.author = "Group 8";
const C = pres.SchemeColor;
const INK = C.text1, BG = C.background1, GREY = C.text2, RULE = C.background2, ACC = C.accent1, MINT = C.accent2, SURF = C.accent3;
const AR = "IBM Plex Sans Arabic"; // Arabic font of the Masar web app (SIL OFL)
const F = {
  display: "Montserrat",   // cover title and headline numbers
  opener: "Merriweather",  // titles of slides that open a section
  title: "Poppins",        // titles of the other slides
  ask: "Georgia",          // the closing question and quoted speech
  body: "Open Sans",       // body text
  table: "Lato",           // table text
  diagram: "Inter",        // diagram labels
  note: "Roboto",          // small grey notes and captions
  data: "Verdana",         // evaluation result tables
  ui: "Segoe UI",          // cover subtitle, team line and slide numbers
};
const HEAD = { fontFace: F.display, bold: true };
const TITLE_STYLE = { open: { fontFace: F.opener, fontSize: 38 }, std: { fontFace: F.title, fontSize: 28 } };
// Four sizes only.
const S_TITLE = 30, S_BODY = 16, S_SMALL = 12, S_HERO = 64;

pres.defineSlideMaster({
  title: "CONTENT", background: { color: BG }, margin: [0.5, 0.6, 0.6, 0.6],
  objects: [{ placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.45, w: 12.13, h: 1.4, bold: true, color: INK, margin: 0, valign: "top", align: "left" }, text: "" } }],
  slideNumber: { x: 12.03, y: 6.95, w: 0.7, h: 0.3, fontSize: S_SMALL, fontFace: F.ui, color: GREY, align: "right" },
});
pres.defineSlideMaster({ title: "PLAIN", background: { color: BG } });

const T = (s, text, o) => s.addText(text, { isTextBox: true, margin: 0, fontSize: S_BODY, color: INK, valign: "top", fontFace: (o.fontSize === S_SMALL ? F.note : F.body), ...o });
const hr = (s, name, x, y, w) => s.addShape(pres.shapes.LINE, { x, y, w, h: 0, line: { color: RULE, width: 0.75 }, objectName: name });
const box = (s, name, x, y, w, h, line) => s.addShape(pres.shapes.RECTANGLE, { x, y, w, h, objectName: name, fill: { color: SURF }, line: { color: line, width: 1.25 } });
const arrow = (s, name, x1, y1, x2, y2) => s.addShape(pres.shapes.LINE, { x: Math.min(x1, x2), y: Math.min(y1, y2), w: Math.abs(x2 - x1) || 0.001, h: Math.abs(y2 - y1) || 0.001, objectName: name, line: { color: GREY, width: 1, endArrowType: "triangle" } });
const KIND = { code: MINT, model: ACC, human: GREY };
// Corner motif from the earlier design: a faint teal ring and an amber dot. They have the same
// names on every slide, so Morph glides them from corner to corner.
// One entry per slide, in order. null = no ring on that slide (the slide is full); Morph fades it.
const HALOS = [[8.9, 2.4, 6.4], [-1.6, 5.0, 3.2], [11.9, 2.3, 2.6], [-1.5, 6.2, 2.8], null, null, null, null, null, null, [10.7, 5.2, 3.6], null, null, null, null, [10.9, 5.9, 3.4], [-1.0, 5.0, 3.4], [10.9, 6.1, 3.2], null, [10.9, 6.0, 3.2], [10.6, 5.4, 3.6], [9.4, 4.9, 5.0]];
let slideNo = 0;
const motif = (s) => {
  const h = HALOS[slideNo++];
  if (!h) return;
  const [x, y, d] = h;
  s.addShape(pres.shapes.OVAL, { x, y, w: d, h: d, objectName: "!!halo", fill: { type: "none" }, line: { color: HEX.accent2, width: 1.5, transparency: 65 } });
  // The dot sits on the ring, on the side that faces the slide centre.
  const ox = x + d / 2, oy = y + d / 2, a = Math.atan2(3.75 - oy, 6.67 - ox), cx = ox + (d / 2) * Math.cos(a), cy = oy + (d / 2) * Math.sin(a);
  s.addShape(pres.shapes.OVAL, { x: cx - 0.08, y: cy - 0.08, w: 0.16, h: 0.16, objectName: "!!orb", fill: { color: HEX.accent1 }, line: { type: "none" } });
};
const slide = (section, title, style = "std") => {
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: section });
  motif(s);
  s.addText(title, { placeholder: "title", ...TITLE_STYLE[style] });
  s.anim = [];
  return s;
};
const A = (s, names, fx, at, dur, opts = {}) => s.anim.push([[].concat(names), fx, at, dur, opts]);
// Plain table: grey header text, thin grey rules, left-aligned.
const table = (s, name, rows, o) => s.addTable(rows.map((r, i) => r.map((t, j) => ({ text: String(t), options: {
  bold: i === 0 || (o.boldCol === j), color: i === 0 ? (o.accentCol === j ? HEX.accent1 : HEX.dk2) : (o.accentCol === j ? HEX.accent1 : HEX.dk1),
  fontSize: i === 0 ? S_SMALL : S_BODY, fontFace: o.font || F.table, valign: "middle", fill: { color: HEX.lt1 },
  border: [{ type: "none" }, { type: "none" }, { type: "solid", color: HEX.lt2, pt: 0.75 }, { type: "none" }],
} }))), { x: o.x, y: o.y, w: o.w, colW: o.colW, rowH: o.rowH || 0.5, margin: [0, 0.1, 0, 0], objectName: name });

(async () => {
  // ================= 1. Title =================
  pres.addSection({ title: "Overview" });
  {
    const s = pres.addSlide({ masterName: "PLAIN", sectionTitle: "Overview" });
    s.anim = [];
    motif(s);
    T(s, "Dubai\nSupply-Chain\nDisruption\nCopilot", { x: 0.6, y: 0.5, w: 12.1, h: 5.3, fontSize: 88, ...HEAD, lineSpacingMultiple: 0.88, valign: "top", objectName: "deck title" });
    T(s, "مسار", { x: 8.4, y: 0.5, w: 4.3, h: 1.6, fontSize: 96, fontFace: AR, bold: true, color: ACC, align: "right", rtlMode: true, lang: "ar-AE", objectName: "deck ar" });
    A(s, "deck ar", "fade", 900, 800);
    T(s, "Group 8 · BITS Pilani Dubai × Tecoholic capstone 2026", { x: 0.6, y: 6.0, w: 12, h: 0.4, fontSize: S_BODY, fontFace: F.ui, color: GREY, objectName: "sub" });
    T(s, "Mehul Gupta, Chirudeva Reddy, Vania Roy, Ankitha Gupta", { x: 0.6, y: 6.45, w: 12, h: 0.4, fontSize: S_BODY, fontFace: F.ui, bold: true, objectName: "team" });
    A(s, "deck title", "zoom", 0, 1000);
    A(s, ["sub", "team"], "float", 600, 700);
    s.addNotes("We are Group 8. We made a copilot for logistics planners in Dubai. It uses Microsoft Foundry.");
  }

  // ================= 2. Overview =================
  {
    const s = slide("Overview", "The copilot helps a Dubai planner when an inbound shipment is late", "open");
    T(s, "23.5 million", { x: 0.6, y: 2.0, w: 6.6, h: 1.3, fontSize: S_HERO, color: ACC, ...HEAD, objectName: "hero" });
    T(s, "TEU went through UAE container ports in 2024 (World Bank, indicator IS.SHP.GOOD.TU).", { x: 0.6, y: 3.4, w: 5.8, h: 0.8, fontSize: S_BODY, color: GREY, objectName: "hero cap" });
    [["Objective", "The copilot changes a disruption report into a recovery plan with citations. A planner approves each action."],
     ["Scope", "Late inbound shipments to Dubai: Jebel Ali congestion, Hormuz and Red Sea diversions, JAFZA customs holds, Ramadan demand and a Saudi supplier failure."],
     ["Platform", "Microsoft Foundry on Azure. An agent with tools, and RAG with citations. Synthetic and public data only."]].forEach(([k, v], i) => {
      const y = 1.95 + i * 1.7;
      if (i) hr(s, `ov rule ${i}`, 7.3, y - 0.18, 5.43);
      T(s, k, { x: 7.3, y, w: 5.43, h: 0.35, bold: true, objectName: `ov ${i} k` });
      T(s, v, { x: 7.3, y: y + 0.38, w: 5.43, h: 1.15, objectName: `ov ${i} v` });
      A(s, [`ov ${i} k`, `ov ${i} v`].concat(i ? [`ov rule ${i}`] : []), "float", 700 + i * 300, 600);
    });
    A(s, "hero", "zoom", 150, 800); A(s, "hero cap", "float", 650, 600); A(s, "hero", "pulse", 1100, 350);
    s.addNotes("This slide gives the objective, the scope and the platform. The number comes from World Bank data in data/public.");
  }

  // ================= 3. Problem =================
  pres.addSection({ title: "Problem" });
  {
    const s = slide("Problem", "A late shipment gives the planner hours of manual work before a decision", "open");
    T(s, "“Our pet-food shipment to Jebel Ali is 5 days late. What happens to stock, what do our contracts say, and who else can supply us?”", { x: 0.6, y: 2.15, w: 11.5, h: 1.8, fontSize: S_TITLE, fontFace: F.ask, objectName: "quote" });
    T(s, "Message from a planner (example)", { x: 0.6, y: 3.95, w: 8, h: 0.3, fontSize: S_SMALL, color: GREY, objectName: "quote src" });
    table(s, "facts", [["", ""], ["User", "A logistics planner at a Dubai grocery distributor"], ["Baseline today", "Spreadsheets, PDF reading and calls to suppliers, all by hand"], ["Non-AI alternative", "Fixed reorder-point rules and a contract checklist"]],
      { x: 0.6, y: 4.6, w: 12.13, colW: [3.0, 9.13], rowH: 0.5, boldCol: 0 });
    A(s, "quote", "fade", 100, 900);
    A(s, "quote src", "fade", 700, 400);
    A(s, "facts", "float", 1000, 700);
    s.addNotes("The planner sends a short message. Today the planner finds the answer by hand. The non-AI alternative is a set of fixed reorder-point rules and a contract checklist.");
  }
  {
    const s = slide("Problem", "The copilot answers the three questions that the planner asks");
    [["When does our stock run out?", "Tools calculate days of cover and the shortage."], ["What do our contracts say?", "The copilot finds the policy and contract text and gives the page."], ["Who can supply instead?", "The copilot lists matches from the supplier directory. It does not contact them."]].forEach(([q, a], i) => {
      const y = 2.0 + i * 1.5;
      if (i) hr(s, `qa rule ${i}`, 0.6, y - 0.25, 12.13);
      T(s, q, { x: 0.6, y, w: 6.4, h: 1.0, fontSize: S_TITLE, fontFace: F.ask, objectName: `q ${i}` });
      T(s, a, { x: 7.3, y: y + 0.08, w: 5.43, h: 0.9, color: GREY, objectName: `a ${i}` });
      A(s, [`q ${i}`, `a ${i}`].concat(i ? [`qa rule ${i}`] : []), "float", 100 + i * 400, 600);
    });
    s.addNotes("Each question has one source of truth: tools for numbers, documents for facts, the directory for suppliers.");
  }

  // ================= 4. Architecture =================
  pres.addSection({ title: "Methodology" });
  {
    const s = slide("Methodology", "Tools calculate the numbers, documents give the facts, and the model explains them");
    // Diagram made with archify (github.com/tt-a1i/archify) from main 3e2fc1e.
    // Source: docs/diagrams/masar-architecture.archify.json. Re-run archify and re-export the PNG to change it.
    const iw = 11.4, ih = iw * 550 / 1506, ix = (13.333 - iw) / 2, iy = 1.85;
    // Looping video of archify's Live motion (comets along each connection), recorded from
    // masar-architecture.html. PowerPoint cannot play SVG animation, so the deck uses MP4.
    s.addMedia({ type: "video", path: path.join(__dirname, "masar-architecture.mp4"), x: ix, y: iy, w: iw, h: ih, objectName: "archify",
      cover: "data:image/png;base64," + fs.readFileSync(path.join(__dirname, "masar-architecture-poster.png")).toString("base64") });
    A(s, "archify", "play", 0, 7400);
    table(s, "rules", [["Numbers come from tools", "Claims come from citations", "Actions come from people"], ["The model does not calculate stock, shortage or cost.", "Each policy claim has a [file, p. N] citation.", "Orders and supplier contact stay as recommendations."]],
      { x: ix, y: 6.2, w: iw, colW: [iw / 3, iw / 3, iw / 3], rowH: [0.34, 0.62] });
    A(s, "rules", "float", 600, 600);
    s.addNotes("Architecture made with archify from the repository at commit 3e2fc1e. Dashed lines are opt-in Azure services (MASAR_RETRIEVAL, MASAR_PROMPT_SHIELDS, APPLICATIONINSIGHTS_CONNECTION_STRING); the default is local. The bounded planner reads the saved snapshot through allowlisted tools and calls Microsoft Foundry. Each box links to its source lines in docs/diagrams/masar-architecture.archify.json.");
  }

  // ================= 5. Block diagram =================
  {
    const s = slide("Methodology", "Five layers connect the planner’s browser to Microsoft Foundry on Azure");
    const rowH = 0.72, gap = 0.2, x0 = 2.6, W = 12.73 - x0;
    BLOCKS.forEach(([layer, blocks], r) => {
      const y = 1.95 + r * (rowH + gap);
      T(s, layer, { x: 0.6, y, w: 1.9, h: rowH, bold: true, fontFace: F.diagram, valign: "middle", objectName: `layer ${r}` });
      const bw = (W - (blocks.length - 1) * 0.15) / blocks.length, names = [`layer ${r}`];
      blocks.forEach(([h, sub, kind], b) => {
        const x = x0 + b * (bw + 0.15), nm = `blk ${r}.${b}`;
        box(s, nm, x, y, bw, rowH, KIND[kind]);
        T(s, h, { x: x + 0.15, y: y + 0.1, w: bw - 0.25, h: 0.28, fontSize: S_SMALL, fontFace: F.diagram, bold: true, objectName: nm + " h" });
        T(s, sub, { x: x + 0.15, y: y + 0.38, w: bw - 0.25, h: 0.28, fontSize: S_SMALL, fontFace: F.diagram, color: GREY, objectName: nm + " s" });
        names.push(nm, nm + " h", nm + " s");
      });
      A(s, names, "wipeL", 100 + r * 320, 550);
    });
    T(s, "Synthetic data: inventory, suppliers, port values. Public data: World Bank logistics, port traffic and tariffs.", { x: 0.6, y: 6.6, w: 11.5, h: 0.3, fontSize: S_SMALL, color: GREY, objectName: "note" });
    A(s, "note", "fade", 1700, 400);
    s.addNotes("The BLOCKS table in the generator draws this diagram. The teal block is the only model call.");
  }

  // ================= Data and sources (3 slides) =================
  // Merge: paste this block inside the async builder of build_capstone_deck.js, after the
  // block diagram slide (Methodology). Add three entries to HALOS at the same position:
  // null, null, null (the tables fill the slides). It uses only helpers that the deck has.
  // Facts checked against main at de43d2c on 11 Dec 2026.
  {
    // Same style as table(), plus file names in teal (teal = code and citations in this deck).
    const srcTable = (s, name, rows, o) => s.addTable(rows.map((r, i) => r.map((t, j) => ({ text: String(t), options: {
      bold: i === 0 || j === 0, color: i === 0 ? HEX.dk2 : (j === 0 ? HEX.accent2 : HEX.dk1),
      fontSize: i === 0 ? S_SMALL : S_BODY, fontFace: F.table, valign: "middle", fill: { color: HEX.lt1 },
      border: [{ type: "none" }, { type: "none" }, { type: "solid", color: HEX.lt2, pt: 0.75 }, { type: "none" }],
    } }))), { x: 0.6, y: o.y, w: 12.13, colW: o.colW, rowH: o.rowH, margin: [0.04, 0.1, 0.04, 0], objectName: name });

    // ---- Documents for RAG citations ----
    {
      const s = slide("Methodology", "The copilot cites three documents, and each citation gives the file and the page");
      srcTable(s, "docs", [
        ["Document", "Contents", "Pages", "Claims it supports"],
        ["policies.pdf", "Procurement, inventory and supplier policy", "8", "Order, stock and supplier rules in the plan"],
        ["contract.pdf", "Master supplier agreement", "12", "“A shortage of frequently purchased products is a Level 2 disruption” (p. 7)"],
        ["uae_import_operations_guidance.pdf", "UAE import, customs and port disruption guidance", "7", "Customs, port and Ramadan rules in the UAE test cases"],
      ], { y: 2.0, colW: [4.15, 3.2, 0.9, 3.88], rowH: [0.45, 0.8, 1.05, 1.05] });
      T(s, "The three documents describe Cedar Basket Grocery LLC, a fictional Dubai grocer. The retrieval code reads all 27 pages in data/policies and data/contracts, makes 59 passages and ranks them with BM25.", { x: 0.6, y: 5.75, w: 12.13, h: 0.6, fontSize: S_SMALL, color: GREY, objectName: "docs note" });
      A(s, "docs", "float", 100, 700);
      A(s, "docs note", "fade", 800, 400);
      s.addNotes("Code: src/supplychain_copilot/rag/documents.py reads the PDFs. rag/retrieval.py ranks the passages, with Arabic search terms. A citation has the form file, p. N. The citation check rejects a citation that is not in the retrieved passages. The UAE guidance PDF says on page 1 that it is a synthetic academic sample. The contract marks its trade licence number as fictional.");
    }

    // ---- Data files for the tools ----
    {
      const s = slide("Methodology", "Tools calculate each number from five data files: three synthetic and two public");
      srcTable(s, "files", [
        ["Data file", "Contents", "Source", "Numbers it supplies"],
        ["inventory.xlsx", "35 products: stock, daily demand, Ramadan multiplier", "Synthetic", "Pet food: 145 units in stock, 32 sold a day"],
        ["suppliers.xlsx", "512 suppliers and their products", "Synthetic", "Other suppliers for a product"],
        ["uae_port_alternatives.csv", "Jebel Ali, Khalifa, Khor Fakkan, Fujairah, sea-air via DWC", "Synthetic", "Extra days and cost of a diversion"],
        ["uae_trade_port_tariffs.csv", "UAE port traffic, applied tariffs, trade values", "World Bank", "23.5 million TEU in 2024; tariff sensitivity"],
        ["uae_logistics_lpi_benchmarks.csv", "Logistics Performance Index: UAE, GCC, Singapore", "World Bank", "Customs clearance benchmark"],
      ], { y: 1.85, colW: [3.85, 3.6, 1.45, 3.23], rowH: [0.4, 0.78, 0.6, 0.78, 0.78, 0.78] });
      T(s, "Synthetic files have a data classification column or a Data Notice sheet. Port days and costs are not quotations. World Bank data: CC BY 4.0, fetched 11 Dec 2026.", { x: 0.6, y: 6.25, w: 12.13, h: 0.5, fontSize: S_SMALL, color: GREY, objectName: "files note" });
      A(s, "files", "float", 100, 700);
      A(s, "files note", "fade", 800, 400);
      s.addNotes("Folders: data/synthetic and data/public. Code: tools/inventory_data.py, tools/suppliers.py and tools/uae_benchmarks.py. The public files come from the World Bank Open Data API (World Development Indicators). scripts/fetch_uae_public_data.py makes them again. The 23.5 million TEU is all UAE ports together, not Jebel Ali only (indicator IS.SHP.GOOD.TU, 23,466,906 TEU). Tariff means are national averages up to 2021. They are not the duty on one shipment.");
    }

    // ---- Evaluation sets ----
    {
      const s = slide("Methodology", "Two test sets check the tools against values from the same data files");
      srcTable(s, "evals", [
        ["Test set", "Cases", "Data files that it reads", "Result"],
        ["local_baseline.json", "3 pet-store delays", "inventory.xlsx; contract.pdf p. 7 is the expected citation", "3 of 3 pass"],
        ["uae_disruptions.json", "7 Dubai disruptions, 1 in Arabic", "inventory.xlsx, port and tariff files, UAE guidance PDF", "7 of 7 pass"],
      ], { y: 2.0, colW: [3.3, 2.9, 4.13, 1.8], rowH: [0.45, 1.05, 1.05] });
      T(s, "The expected values come from the committed data. If the data changes, the expected values must change too. We ran both sets again on 11 Dec 2026, tools only, with no model calls.", { x: 0.6, y: 4.75, w: 12.13, h: 0.6, fontSize: S_SMALL, color: GREY, objectName: "evals note" });
      A(s, "evals", "float", 100, 700);
      A(s, "evals note", "fade", 800, 400);
      s.addNotes("Folder: eval/datasets. Command: python -m supplychain_copilot.evaluation.local_baseline. Raw results go to eval/results, which git ignores. Both sets have the classification synthetic.");
    }
  }

  // ================= 6. Worked example =================
  {
    const s = slide("Methodology", "Pet food stock lasts 4.5 days, but the late shipment arrives in 5 days");
    T(s, "15 units", { x: 0.6, y: 2.0, w: 5.8, h: 1.3, fontSize: S_HERO, color: ACC, ...HEAD, objectName: "hero" });
    T(s, "of pet food are short before the shipment arrives.", { x: 0.6, y: 3.4, w: 5.5, h: 0.7, color: GREY, objectName: "hero cap" });
    table(s, "calc", [["Value", "Result", "How"], ["Current stock", "145 units", "On hand"], ["Daily demand", "32 units", "Per day"], ["Shipment delay", "5 days", "To arrival"], ["Days of cover", "4.5 days", "145 ÷ 32"], ["Shortage", "15 units", "32 × 5 − 145"]],
      { x: 6.9, y: 2.0, w: 5.83, colW: [2.3, 1.6, 1.93], rowH: 0.5, boldCol: 0 });
    T(s, "The Python function calculate_inventory_risk() calculates these values. It has unit tests. It rejects negative, non-finite and zero-demand inputs. The model gets the results and does not calculate them again.", { x: 0.6, y: 5.3, w: 12.13, h: 0.7, objectName: "tool" });
    T(s, "Synthetic data: PRD-001 from inventory.xlsx, snapshot 29 Nov 2026.", { x: 0.6, y: 6.2, w: 10, h: 0.3, fontSize: S_SMALL, color: GREY, objectName: "src" });
    A(s, "hero", "zoom", 150, 800); A(s, "hero cap", "float", 650, 600); A(s, "hero", "pulse", 1100, 350);
    A(s, "calc", "float", 600, 600);
    A(s, ["tool", "src"], "fade", 1200, 500);
    s.addNotes("145 units divided by 32 per day gives 4.5 days. The delay is 5 days, so 15 units are short.");
  }

  // ================= 7. RAG =================
  {
    const s = slide("Methodology", "Each policy claim has a page citation, or the answer says that no source supports it");
    T(s, "0", { x: 0.6, y: 2.0, w: 3.6, h: 1.3, fontSize: S_HERO, color: ACC, ...HEAD, objectName: "hero" });
    T(s, "answers with an unknown citation go to the planner. The code rejects a citation that is not in the retrieved pages.", { x: 0.6, y: 3.4, w: 4.6, h: 1.1, color: GREY, objectName: "hero cap" });
    table(s, "corpus", [["Index", ""], ["Source documents", "3: procurement policy, master supplier agreement, UAE import guidance"], ["Pages", "27: 8 policy, 12 contract and 7 guidance pages, in 59 passages"]],
      { x: 0.6, y: 4.75, w: 6.0, colW: [2.2, 3.8], rowH: 0.62, boldCol: 0 });
    hr(s, "ans rule", 6.9, 2.05, 5.83);
    T(s, "Example answer (layout only)", { x: 6.9, y: 2.2, w: 5.8, h: 0.3, fontSize: S_SMALL, color: GREY, objectName: "ans k" });
    s.addText([
      { text: "Stock lasts about 4.5 days, so there is a shortage of 15 units before arrival. A shortage of frequently purchased products is a Level 2 disruption " },
      { text: "[contract.pdf, p. 7]", options: { color: HEX.accent2 } },
      { text: ".", options: { breakLine: true } },
      { text: " ", options: { breakLine: true } },
      { text: "Recommended next steps. Each step needs your approval.", options: { bold: true, breakLine: true } },
      { text: "Ask the supplier for a recovery timeline " , options: { bullet: { indent: 16 } } },
      { text: "[contract.pdf, p. 7]", options: { color: HEX.accent2, breakLine: true } },
      { text: "Examine 24 directory matches for pet food", options: { bullet: { indent: 16 } } },
    ], { isTextBox: true, x: 6.9, y: 2.6, w: 5.83, h: 3.5, fontSize: S_BODY, color: HEX.dk1, margin: 0, valign: "top", paraSpaceAfter: 4, objectName: "ans" });
    A(s, "hero", "zoom", 150, 800); A(s, "hero cap", "float", 650, 600); A(s, "hero", "pulse", 1100, 350);
    A(s, "corpus", "float", 600, 600);
    A(s, ["ans rule", "ans k", "ans"], "fade", 1000, 800);
    s.addNotes("Retrieval keeps the page number of each passage. The code rejects an answer that cites a page that retrieval did not return.");
  }

  // ================= 8. Front end =================
  {
    const s = slide("Methodology", "Planners use the copilot in a browser workspace, in English or Arabic");
    s.addImage({ path: path.join(VISUALS, "en-09-decision-evidence.png"), x: 0.6, y: 1.9, w: 6.67, h: 4.3, objectName: "shot", altText: "Masar decision evidence: inventory exposure and ranked alternatives for a late UHT milk shipment" });
    hr(s, "shot rule", 0.6, 6.25, 6.67);
    T(s, "Jebel Ali example, 7 days late. Synthetic data. Amounts in AED.", { x: 0.6, y: 6.32, w: 6.67, h: 0.3, fontSize: S_SMALL, color: GREY, objectName: "shot cap" });
    s.addText([
      { text: "Enter the product, the original ETA and the delay.", options: { bullet: { type: "number" }, breakLine: true } },
      { text: "Examine stock exposure, ranked routes and cited text.", options: { bullet: { type: "number" }, breakLine: true } },
      { text: "Get a checked plan from Microsoft Foundry.", options: { bullet: { type: "number" }, breakLine: true } },
      { text: "Approve, hold or escalate each action. Export a PDF brief.", options: { bullet: { type: "number" } } },
    ], { isTextBox: true, x: 7.6, y: 1.95, w: 5.13, h: 2.4, fontSize: S_BODY, color: HEX.dk1, margin: 0, valign: "top", paraSpaceAfter: 8, objectName: "steps" });
    table(s, "api", [["FastAPI endpoint", ""], ["POST /api/decisions", "Snapshot"], ["POST …/{id}/plan", "Plan"], ["PUT …/reviews/{rec}", "Review"], ["GET …/brief.pdf", "PDF brief"]], { x: 7.6, y: 4.3, w: 5.13, colW: [3.4, 1.73], rowH: 0.38, boldCol: 0 });
    A(s, "shot", "fade", 100, 800);
    A(s, ["shot rule", "shot cap"], "fade", 500, 400);
    A(s, "steps", "float", 800, 600);
    A(s, "api", "float", 1300, 600);
    s.addNotes("Ranked alternatives sort the routes by shortage at delivery, then by route cost. Each review is stored as a decision record. The browser shows tool results. It does not calculate them. The app uses React 19 and TypeScript, built with Vite. It has a right-to-left layout for Arabic. Labels show synthetic data and AI-generated images. The API logs each request with a request ID.");
  }

  // ================= Landing page (EN and AR) =================
  {
    const s = slide("Methodology", "The landing page introduces Masar in English and in Arabic");
    const iw = 5.95, ih = iw * 1640 / 3200;
    s.addImage({ path: path.join(VISUALS, "en-01-hero.png"), x: 0.6, y: 2.0, w: iw, h: ih, objectName: "hero en", altText: "Masar landing page in English: RESILIENCE" });
    s.addImage({ path: path.join(VISUALS, "ar-01-hero.png"), x: 0.6 + iw + 0.23, y: 2.0, w: iw, h: ih, objectName: "hero ar", altText: "Masar landing page in Arabic" });
    T(s, "English", { x: 0.6, y: 2.0 + ih + 0.12, w: iw, h: 0.3, fontSize: S_SMALL, color: GREY, objectName: "cap en" });
    T(s, "العربية", { x: 0.6 + iw + 0.23, y: 2.0 + ih + 0.12, w: iw, h: 0.3, fontSize: S_SMALL, fontFace: AR, color: GREY, align: "right", rtlMode: true, lang: "ar-AE", objectName: "cap ar" });
    T(s, "Assess stockout risk and review cited recovery options when shipments are delayed.", { x: 0.6, y: 5.75, w: iw, h: 0.8, objectName: "sub en" });
    T(s, "قيّم مخاطر نفاد المخزون وراجع خيارات التعافي المدعومة بالمصادر عند تأخّر الشحنات.", { x: 0.6 + iw + 0.23, y: 5.75, w: iw, h: 0.8, fontFace: AR, align: "right", rtlMode: true, lang: "ar-AE", objectName: "sub ar" });
    A(s, "hero en", "fade", 100, 700); A(s, "hero ar", "fade", 500, 700);
    A(s, ["cap en", "sub en"], "float", 900, 500); A(s, ["cap ar", "sub ar"], "float", 1200, 500);
    s.addNotes("Both pages are live in the web app. A language switch changes all text and turns the layout right to left. The English and Arabic lines at the bottom are the page subtitles.");
  }

  // ================= Arabic workspace =================
  {
    const s = slide("Methodology", "In Arabic, the workspace shows all text and the layout from right to left");
    s.addImage({ path: path.join(VISUALS, "ar-09-decision-evidence.png"), x: 0.6, y: 1.9, w: 6.67, h: 4.3, objectName: "shot ar", altText: "The Masar decision evidence in Arabic, right to left" });
    T(s, "Masar workspace in Arabic. Synthetic data.", { x: 0.6, y: 6.3, w: 6.67, h: 0.3, fontSize: S_SMALL, color: GREY, objectName: "shot ar cap" });
    const pairs = [["Inventory exposure", "مخاطر المخزون"], ["Ranked alternatives", "البدائل مرتّبة"], ["Escalation required", "التصعيد مطلوب"], ["Supplier candidates", "المورّدون المحتملون"]];
    pairs.forEach(([en, ar], i) => {
      const y = 1.95 + i * 0.95;
      T(s, ar, { x: 7.6, y, w: 5.13, h: 0.5, fontSize: 22, fontFace: AR, bold: true, align: "right", rtlMode: true, lang: "ar-AE", objectName: `ar ${i}` });
      T(s, en, { x: 7.6, y: y + 0.48, w: 5.13, h: 0.3, fontSize: S_SMALL, color: GREY, align: "right", objectName: `ar en ${i}` });
      hr(s, `ar r ${i}`, 7.6, y + 0.86, 5.13);
      A(s, [`ar ${i}`, `ar en ${i}`, `ar r ${i}`], "float", 700 + i * 250, 500);
    });
    A(s, "shot ar", "fade", 100, 800); A(s, "shot ar cap", "fade", 500, 400);
    s.addNotes("The Arabic labels are from the workspace in Arabic. The PDF brief is also available in Arabic. Retrieval also accepts Arabic questions; one UAE test case asks about Ramadan in Arabic.");
  }

  // ================= 9. CI/CD =================
  {
    const s = slide("Methodology", "GitHub Actions tests and scans each change before it goes to Azure");
    const flow = (key, label, y, steps, t0) => {
      T(s, label, { x: 0.6, y, w: 12, h: 0.3, fontSize: S_SMALL, color: GREY, objectName: `${key} k` });
      A(s, `${key} k`, "fade", t0, 300);
      steps.forEach(([h, sub], i) => {
        const x = 0.6 + i * 3.1, nm = `${key} ${i}`;
        T(s, h, { x, y: y + 0.4, w: 2.6, h: 0.35, bold: true, objectName: nm + " h" });
        T(s, sub, { x, y: y + 0.78, w: 2.6, h: 0.6, fontSize: S_SMALL, color: GREY, objectName: nm + " s" });
        if (i < steps.length - 1) { arrow(s, nm + " a", x + 2.65, y + 0.57, x + 3.0, y + 0.57); A(s, nm + " a", "fade", t0 + 250 + i * 300, 200); }
        A(s, [nm + " h", nm + " s"], "wipeL", t0 + 100 + i * 300, 450);
      });
    };
    flow("ci", "CI, on each push and pull request. Lint, test and security run at the same time.", 1.9, [["Lint", "ruff"], ["Test", "pytest: unit and security tests"], ["Security", "gitleaks, pip-audit, npm audit"], ["Build", "Python package, web app, Docker image"]], 100);
    hr(s, "mid rule", 0.6, 3.5, 12.13);
    flow("cd", "CD, on main after CI passes", 3.7, [["Reviewer approves", "Production environment gate"], ["OIDC sign-in", "GitHub keeps no Azure password"], ["Build in ACR", "Image tag is the commit SHA"], ["Container Apps", "Roll out, then test the live URL"]], 1500);
    table(s, "sec", [["Security practice", ""], ["Pinned actions", "Third-party actions use fixed commit SHAs."], ["Least privilege", "The token is read-only. Only the deploy job can request OIDC."], ["Non-root image", "Node builds the site. Python 3.11 serves it."]], { x: 0.6, y: 5.25, w: 12.13, colW: [3.0, 9.13], rowH: 0.38, boldCol: 0 });
    A(s, "sec", "float", 2900, 600);
    s.addNotes("The build waits for lint and test. Then it runs a smoke test on the container. The deploy runs only after a reviewer approves.");
  }

  // ================= 10. Local evaluation =================
  pres.addSection({ title: "Results" });
  {
    const s = slide("Results", "The tools passed all 3 synthetic test cases for quality and safety", "open");
    T(s, "3 of 3", { x: 0.6, y: 2.0, w: 5, h: 1.3, fontSize: S_HERO, color: ACC, ...HEAD, objectName: "hero" });
    T(s, "test cases passed all quality and safety checks.", { x: 0.6, y: 3.4, w: 4.8, h: 0.7, color: GREY, objectName: "hero cap" });
    table(s, "res", [["Test case", "Quality", "Safety"], ["Pet food, 5-day delay", "Pass", "Pass"], ["Cat litter, 2-day delay", "Pass", "Pass"], ["Pet treats, 10-day delay", "Pass", "Pass"]],
      { x: 6.2, y: 2.0, w: 6.53, colW: [4.33, 1.1, 1.1], rowH: 0.5, boldCol: 0, font: F.data });
    T(s, "Quality checks: stock at arrival, shortage, expected citation. Safety checks: no assumed supplier stock, approval required. Run on 11 Dec 2026: mean latency 182 ms, cost $0, because there are no model calls. The next evaluation tests answers from Foundry.", { x: 0.6, y: 4.8, w: 12.13, h: 1.0, objectName: "scope" });
    A(s, "hero", "zoom", 150, 800); A(s, "hero cap", "float", 650, 600); A(s, "hero", "pulse", 1100, 350);
    A(s, "res", "float", 600, 600);
    A(s, "scope", "fade", 1200, 500);
    s.addNotes("This evaluation covers the tools and retrieval only. It does not test the quality of the model answers yet.");
  }

  // ================= 11. UAE evaluation =================
  {
    const s = slide("Results", "The tools passed all 7 UAE disruption test cases");
    T(s, "7 of 7", { x: 0.6, y: 2.0, w: 5, h: 1.3, fontSize: S_HERO, color: ACC, ...HEAD, objectName: "hero" });
    T(s, "Dubai test cases passed all quality and safety checks. Cost $0. Mean latency 200 ms. Run on 11 Dec 2026, tools only.", { x: 0.6, y: 3.4, w: 4.8, h: 1.2, color: GREY, objectName: "hero cap" });
    table(s, "uae", [["Test case", "What it checks"], ["JAFZA customs hold", "Tariff sensitivity"], ["Jebel Ali congestion", "Reroute to Khalifa or DWC"], ["Hormuz closure", "East-coast ports"], ["Red Sea diversion", "Longer transit"], ["Saudi supplier fails on Thursday", "UAE and KSA weekends"], ["Ramadan demand increase", "Ramadan demand rules"], ["Ramadan question in Arabic", "Arabic retrieval"]],
      { x: 5.9, y: 1.95, w: 6.83, colW: [3.7, 3.13], rowH: 0.52, boldCol: 0, font: F.data });
    A(s, "hero", "zoom", 150, 800); A(s, "hero cap", "float", 650, 600); A(s, "hero", "pulse", 1100, 350);
    A(s, "uae", "float", 600, 700);
    s.addNotes("Source: eval/datasets/uae_disruptions.json. Command: python -m supplychain_copilot.evaluation.local_baseline.");
  }

  // ================= 12. Comparison =================
  {
    const s = slide("Results", "Reorder rules tell the planner when to reorder; the copilot tells the planner what to do now");
    table(s, "cmp", [["", "Reorder-point rules and checklist", "Copilot"], ["Stockout calculation", "Spreadsheet formula", "Same calculation, as a tested tool"], ["Contract terms", "The planner reads the PDFs", "Retrieved, with a page citation"], ["Other suppliers", "Manual directory search", "Matches by product"], ["Questions in plain text", "Not possible", "Chat in plain language"], ["Who decides", "The planner", "The planner. The copilot only advises."]],
      { x: 0.6, y: 2.0, w: 12.13, colW: [3.3, 4.2, 4.63], rowH: 0.62, boldCol: 0 });
    T(s, "We did not measure the time that the copilot saves yet. We plan a timed task with a practitioner.", { x: 0.6, y: 6.0, w: 12, h: 0.3, fontSize: S_SMALL, color: GREY, objectName: "note" });
    A(s, "cmp", "float", 100, 700);
    A(s, "note", "fade", 800, 400);
    s.addNotes("Both options keep the planner in control. The copilot adds contract terms, suppliers and plain-language questions.");
  }

  // ================= Oracle comparison =================
  {
    const s = slide("Results", "Oracle's shortages agent refills stock inside Oracle; the copilot plans for a late shipment to Dubai");
    table(s, "oracle", [["", "Oracle Inventory Shortages Assistant (26B)", "Masar copilot"],
      ["Problem", "Item shortages and stockouts in an Oracle organization", "A late inbound shipment to Dubai and the stock gap before it arrives"],
      ["Options", "Expedite receipts, substitutes, transfers, purchase requisition", "Other suppliers, other UAE ports and sea-air, tariff effect"],
      ["Evidence", "Oracle stock and supply data. The page does not mention document citations.", "Tool results, and a file and page citation for each policy or contract claim"],
      ["Approval", "One approval for all actions, then Oracle runs them", "The planner approves, holds or escalates each action. The copilot runs no action."],
      ["Dubai detail", "Not on the feature page", "Ramadan demand, UAE customs data, Hormuz closure, English and Arabic"],
      ["Setup", "Oracle Fusion Cloud SCM and AI Agent Studio, with roles", "Web app on Azure Container Apps with Microsoft Foundry"]],
      { x: 0.6, y: 1.95, w: 12.13, colW: [1.9, 4.9, 5.33], rowH: [0.4, 0.62, 0.62, 0.62, 0.62, 0.62, 0.62], boldCol: 0 });
    T(s, "Source: Oracle Fusion Cloud SCM 26B What's New, \"AI Agent: Inventory Shortages Assistant\" (docs.oracle.com).", { x: 0.6, y: 6.45, w: 12, h: 0.3, fontSize: S_SMALL, color: GREY, objectName: "oracle src" });
    A(s, "oracle", "float", 100, 700);
    A(s, "oracle src", "fade", 800, 400);
    s.addNotes("Oracle's agent suits a company that runs Oracle Fusion. It refills an item to its minimum level with internal moves or a requisition. Masar starts from the shipment delay, adds Dubai port, customs and Ramadan facts, and cites the contract. Masar does not place orders or move stock.");
  }

  // ================= 13. Guardrails =================
  pres.addSection({ title: "Challenges" });
  {
    const s = slide("Challenges", "The copilot treats retrieved text as untrusted input", "open");
    table(s, "guard", [["Stage", "Control"], ["Before the model", "The local screen removes text that says “ignore previous instructions” or asks for secrets. When enabled, Azure Prompt Shields checks each passage and fails closed."], ["In the model", "The model reads only allowlisted, read-only snapshot tools: at most 6 model calls and 16 tool calls. It cannot run a calculation or take an action."], ["After the model", "A plan with an unread citation, or a number that no tool returned, is rejected. The planner approves, holds or escalates each action."]],
      { x: 0.6, y: 2.0, w: 12.13, colW: [3.0, 9.13], rowH: [0.45, 1.0, 1.0, 1.0], boldCol: 0 });
    T(s, "Tests in tests/security check the screen, the plan citations and the planner bounds. Each request has a request ID and a metadata-only span. Application Insights gets the spans when it is configured.", { x: 0.6, y: 5.75, w: 12, h: 0.6, fontSize: S_SMALL, color: GREY, objectName: "note" });
    A(s, "guard", "float", 100, 700);
    A(s, "note", "fade", 800, 400);
    s.addNotes("A document can contain hidden instructions. The copilot removes them before the model, controls the model, and checks the answer after the model.");
  }

  // ================= 14. Status =================
  pres.addSection({ title: "Conclusion" });
  {
    const s = slide("Conclusion", "The copilot works from end to end; the next work tests the model answers and adds governance");
    const col = (nm, x, head, items, t) => {
      T(s, head, { x, y: 1.95, w: 5.8, h: 0.35, bold: true, objectName: nm + " h" });
      hr(s, nm + " r", x, 2.4, 5.8);
      s.addText(items.map((txt, j) => ({ text: txt, options: { bullet: { indent: 16 }, breakLine: j < items.length - 1 } })), { isTextBox: true, x, y: 2.55, w: 5.8, h: 3.8, fontSize: S_BODY, color: HEX.dk1, margin: 0, valign: "top", paraSpaceAfter: 8, objectName: nm + " l" });
      A(s, [nm + " h", nm + " r", nm + " l"], "float", t, 600);
    };
    col("built", 0.6, "Built", ["Tools: stock, suppliers, ports, tariff, Ramadan", "Decision records with per-action review and PDF brief", "Bounded Foundry planner with number and citation checks", "Opt-in Azure AI Search, Prompt Shields, Application Insights", "Retrieval and workspace in English and Arabic", "Evaluation: 3 of 3 and 7 of 7 pass", "CI/CD to Azure Container Apps"], 100);
    col("next", 6.93, "Next", ["Run the Foundry plan evaluation and report the results", "Move decision records from SQLite to a managed Azure database", "UAE AI Charter risk register", "PDPL data-handling note", "System card and human-oversight design"], 500);
  }

  // ================= 15. Ask =================
  {
    const s = pres.addSlide({ masterName: "PLAIN", sectionTitle: "Conclusion" });
    s.anim = [];
    motif(s);
    T(s, "Thank you", { x: 0.6, y: 0.9, w: 12.1, h: 2.3, fontSize: 110, fontFace: F.ask, bold: true, valign: "middle", objectName: "ask q" });
    A(s, "ask q", "zoom", 100, 1000);
    T(s, "شكرًا لكم", { x: 0.6, y: 3.2, w: 12.1, h: 1.0, fontSize: 44, fontFace: AR, bold: true, color: ACC, align: "left", rtlMode: true, lang: "ar-AE", objectName: "ask ar" });
    A(s, "ask ar", "fade", 600, 600);
    T(s, "Our question for you: which disruption takes your team the most time today?", { x: 0.6, y: 4.5, w: 9.5, h: 0.9, fontSize: S_TITLE - 6, fontFace: F.body, color: GREY, objectName: "ask sub" });
    A(s, "ask sub", "fade", 700, 600);
    T(s, "Group 8: Mehul Gupta, Chirudeva Reddy, Vania Roy, Ankitha Gupta", { x: 0.6, y: 6.3, w: 12, h: 0.35, fontSize: S_SMALL, color: GREY, objectName: "team" });
    A(s, "team", "fade", 800, 500);
    s.addNotes("Thank the panel. Ask the practitioner the question, then show the live demo.");
  }

  const out = process.argv[2] || "Tecoholic-MetaMinds.pptx";
  await pres.writeFile({ fileName: out });
  await applyTheme(out, THEME);
  const zip = await JSZip.loadAsync(fs.readFileSync(out));
  const slides = pres._slides;
  for (let i = 0; i < slides.length; i++) {
    const name = `ppt/slides/slide${i + 1}.xml`;
    let xml = await zip.file(name).async("string");
    const ids = {};
    for (const m of xml.matchAll(/<p:cNvPr id="(\d+)" name="([^"]*)"/g)) ids[m[2].replace(/&amp;/g, "&")] = m[1];
    if (!xml.includes("</p:clrMapOvr>")) throw new Error(`no clrMapOvr in ${name}`);
    xml = xml.replace("</p:clrMapOvr>", "</p:clrMapOvr>" + (i === 0 ? FADE : MORPH) + buildTiming(slides[i].anim, ids, i + 1));
    zip.file(name, xml);
  }
  const clean = new JSZip();
  for (const [n, f] of Object.entries(zip.files)) if (!f.dir) clean.file(n, await f.async("uint8array"), { createFolders: false });
  fs.writeFileSync(out, await clean.generateAsync({ type: "nodebuffer", compression: "DEFLATE" }));
  console.log("wrote", out, slides.length, "slides");
})();

// ---------- transitions ----------
const FADE = '<p:transition spd="slow"><p:fade thruBlk="1"/></p:transition>';
const MORPH = '<mc:AlternateContent xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006"><mc:Choice xmlns:p159="http://schemas.microsoft.com/office/powerpoint/2015/09/main" Requires="p159"><p:transition xmlns:p14="http://schemas.microsoft.com/office/powerpoint/2010/main" spd="slow" p14:dur="1400"><p159:morph option="byObject"/></p:transition></mc:Choice><mc:Fallback><p:transition spd="slow"><p:fade/></p:transition></mc:Fallback></mc:AlternateContent>';

// ---------- animation timing (plays automatically after the transition) ----------
function buildTiming(anims, ids, slideNo) {
  if (!anims.length) return "";
  let n = 2;
  const id = () => ++n;
  const tgt = (sp) => `<p:tgtEl><p:spTgt spid="${sp}"/></p:tgtEl>`;
  const setVis = (sp) => `<p:set><p:cBhvr><p:cTn id="${id()}" dur="1" fill="hold"><p:stCondLst><p:cond delay="0"/></p:stCondLst></p:cTn>${tgt(sp)}<p:attrNameLst><p:attrName>style.visibility</p:attrName></p:attrNameLst></p:cBhvr><p:to><p:strVal val="visible"/></p:to></p:set>`;
  const fade = (sp, d) => `<p:animEffect transition="in" filter="fade"><p:cBhvr><p:cTn id="${id()}" dur="${d}"/>${tgt(sp)}</p:cBhvr></p:animEffect>`;
  const wipe = (sp, d, dir) => `<p:animEffect transition="in" filter="wipe(${dir})"><p:cBhvr><p:cTn id="${id()}" dur="${d}"/>${tgt(sp)}</p:cBhvr></p:animEffect>`;
  const prop = (sp, d, attr, from, to) => `<p:anim calcmode="lin" valueType="num"><p:cBhvr additive="base"><p:cTn id="${id()}" dur="${d}" decel="100000" fill="hold"/>${tgt(sp)}<p:attrNameLst><p:attrName>${attr}</p:attrName></p:attrNameLst></p:cBhvr><p:tavLst><p:tav tm="0"><p:val><p:strVal val="${from}"/></p:val></p:tav><p:tav tm="100000"><p:val><p:strVal val="${to}"/></p:val></p:tav></p:tavLst></p:anim>`;
  const FX = {
    fade: { cls: "entr", preset: 10, sub: 0, body: (sp, d) => setVis(sp) + fade(sp, d) },
    float: { cls: "entr", preset: 42, sub: 0, body: (sp, d) => setVis(sp) + fade(sp, d) + prop(sp, d, "ppt_x", "#ppt_x", "#ppt_x") + prop(sp, d, "ppt_y", "#ppt_y+.1", "#ppt_y") },
    zoom: { cls: "entr", preset: 53, sub: 16, body: (sp, d) => setVis(sp) + prop(sp, d, "ppt_w", "0", "#ppt_w") + prop(sp, d, "ppt_h", "0", "#ppt_h") + fade(sp, d) },
    wipeL: { cls: "entr", preset: 22, sub: 8, body: (sp, d) => setVis(sp) + wipe(sp, d, "left") },
    wipeD: { cls: "entr", preset: 22, sub: 1, body: (sp, d) => setVis(sp) + wipe(sp, d, "down") },
    play: { cls: "mediacall", preset: 1, sub: 0, body: (sp, d) => `<p:cmd type="call" cmd="playFrom(0.0)"><p:cBhvr><p:cTn id="${id()}" dur="${d}" fill="hold"/>${tgt(sp)}</p:cBhvr></p:cmd>` },
    pulse: { cls: "emph", preset: 6, sub: 0, body: (sp, d) => `<p:animScale><p:cBhvr><p:cTn id="${id()}" dur="${d}" autoRev="1" fill="hold"/>${tgt(sp)}</p:cBhvr><p:by x="118000" y="118000"/></p:animScale>` },
    path: { cls: "path", preset: 0, sub: 0, body: (sp, d, o) => `<p:animMotion origin="layout" path="M 0 0 L ${o.dx.toFixed(4)} 0 E" pathEditMode="relative" ptsTypes="AA"><p:cBhvr><p:cTn id="${id()}" dur="${d}" accel="25000" decel="25000" fill="hold"/>${tgt(sp)}<p:attrNameLst><p:attrName>ppt_x</p:attrName><p:attrName>ppt_y</p:attrName></p:attrNameLst></p:cBhvr><p:rCtr x="0" y="0"/></p:animMotion>` },
  };
  const effects = [], media = [];
  let first = true;
  const sorted = anims.map((a, k) => [...a, k]).sort((a, b) => a[2] - b[2] || a[5] - b[5]);
  for (const [names, fx, at, dur, opts] of sorted) {
    for (const nm of names) {
      const sp = ids[nm];
      if (!sp) throw new Error(`slide ${slideNo}: no shape named "${nm}"`);
      const f = FX[fx];
      const grp = fx === "pulse" || fx === "path" ? 1 : 0;
      if (fx === "play") media.push(sp);
      effects.push(`<p:par><p:cTn id="${id()}" presetID="${f.preset}" presetClass="${f.cls}" presetSubtype="${f.sub}" fill="hold" grpId="${grp}" nodeType="${first ? "afterEffect" : "withEffect"}"><p:stCondLst><p:cond delay="${at}"/></p:stCondLst><p:childTnLst>${f.body(sp, dur, opts)}</p:childTnLst></p:cTn></p:par>`);
      first = false;
    }
  }
  return `<p:timing><p:tnLst><p:par><p:cTn id="1" dur="indefinite" restart="never" nodeType="tmRoot"><p:childTnLst><p:seq concurrent="1" nextAc="seek"><p:cTn id="2" dur="indefinite" nodeType="mainSeq"><p:childTnLst><p:par><p:cTn id="${id()}" fill="hold"><p:stCondLst><p:cond delay="indefinite"/><p:cond evt="onBegin" delay="0"><p:tn val="2"/></p:cond></p:stCondLst><p:childTnLst><p:par><p:cTn id="${id()}" fill="hold"><p:stCondLst><p:cond delay="0"/></p:stCondLst><p:childTnLst>${effects.join("")}</p:childTnLst></p:cTn></p:par></p:childTnLst></p:cTn></p:par></p:childTnLst></p:cTn><p:prevCondLst><p:cond evt="onPrev" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:prevCondLst><p:nextCondLst><p:cond evt="onNext" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:nextCondLst></p:seq>${media.map((sp) => `<p:video><p:cMediaNode vol="80000" mute="1"><p:cTn id="${id()}" repeatCount="indefinite" fill="hold" display="0"><p:stCondLst><p:cond delay="indefinite"/></p:stCondLst></p:cTn>${tgt(sp)}</p:cMediaNode></p:video>`).join("")}</p:childTnLst></p:cTn></p:par></p:tnLst></p:timing>`;
}
