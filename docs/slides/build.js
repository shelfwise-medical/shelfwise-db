// ShelfWise Medical: table-fair deck (docs/playbook.md).
// Rebuild: npm install pptxgenjs in any folder, then NODE_PATH=<that folder>/node_modules node docs/slides/build.js docs/slides/shelfwise-fair.pptx
const pptxgen = require("pptxgenjs");
const out = process.argv[2] || "shelfwise-fair.pptx";

const C = {
  navy: "12233B", ink: "1F2937", ice: "E3EEF7", frost: "F5F9FC", blue: "2B6CB0",
  red: "D7263D", green: "1F8A70", grey: "6B7280", line: "C9D6E3", white: "FFFFFF",
};
const H = "Trebuchet MS", B = "Calibri";

const p = new pptxgen();
p.layout = "LAYOUT_WIDE"; // 13.333 x 7.5
p.title = "ShelfWise Medical";

function frame(s, n, dark) {
  // motif: thick cold-blue bar on the left edge, red tip = the thermometer
  s.addShape(p.ShapeType.rect, { x: 0, y: 0, w: 0.22, h: 7.5, fill: { color: dark ? C.blue : C.navy } });
  s.addShape(p.ShapeType.rect, { x: 0, y: 6.6, w: 0.22, h: 0.9, fill: { color: C.red } });
  s.addText(`ShelfWise Medical  ·  ${n}`, {
    x: 0.6, y: 7.0, w: 6, h: 0.3, fontFace: B, fontSize: 10, color: dark ? "9FB3C8" : C.grey, margin: 0,
  });
}
function title(s, t, dark, sub) {
  s.addText(t, { x: 0.6, y: 0.45, w: 12.2, h: 0.8, fontFace: H, fontSize: 36, bold: true,
    color: dark ? C.white : C.navy, margin: 0 });
  if (sub) s.addText(sub, { x: 0.6, y: 1.25, w: 12.2, h: 0.45, fontFace: B, fontSize: 18,
    italic: true, color: dark ? "BFD3E6" : C.grey, margin: 0 });
}

// 1 Title ------------------------------------------------------------------
{
  const s = p.addSlide(); s.background = { color: C.navy }; frame(s, 1, true);
  s.addText("ShelfWise Medical", { x: 0.9, y: 2.0, w: 8.5, h: 1.2, fontFace: H, fontSize: 54, bold: true, color: C.white, margin: 0 });
  s.addText("Safe stock for the cold chain", { x: 0.9, y: 3.2, w: 8.5, h: 0.6, fontFace: B, fontSize: 26, color: "BFD3E6", margin: 0 });
  s.addText("A warehouse database that stops warm insulin before it leaves the building",
    { x: 0.9, y: 4.1, w: 7.6, h: 0.9, fontFace: B, fontSize: 18, italic: true, color: "9FB3C8", margin: 0 });
  // thermometer
  s.addShape(p.ShapeType.roundRect, { x: 10.3, y: 1.3, w: 0.7, h: 4.2, fill: { color: "1D3557" }, line: { color: "9FB3C8", width: 2 }, rectRadius: 0.35 });
  s.addShape(p.ShapeType.ellipse, { x: 10.05, y: 5.1, w: 1.2, h: 1.2, fill: { color: C.red }, line: { color: "9FB3C8", width: 2 } });
  s.addShape(p.ShapeType.rect, { x: 10.5, y: 3.4, w: 0.3, h: 2.0, fill: { color: C.red } });
  [["8 °C", 3.35], ["2 °C", 4.7]].forEach(([t, y]) => {
    s.addShape(p.ShapeType.line, { x: 11.05, y: y + 0.15, w: 0.4, h: 0, line: { color: "BFD3E6", width: 1.5 } });
    s.addText(t, { x: 11.5, y, w: 1.2, h: 0.3, fontFace: B, fontSize: 14, color: "BFD3E6", margin: 0 });
  });
  s.addText("Databases (10D) · HSBI · Winter semester 2026/27 · Table fair, 17 December 2026",
    { x: 0.9, y: 6.2, w: 9, h: 0.35, fontFace: B, fontSize: 13, color: "9FB3C8", margin: 0 });
  s.addNotes("Anshpreet (narrator): We are ShelfWise Medical. We supply 120 pharmacies and clinics around Bielefeld. A third of our products are insulin, vaccines and biologics, and they must stay between 2 and 8 degrees.");
}

// 2 Problem ----------------------------------------------------------------
{
  const s = p.addSlide(); s.background = { color: C.navy }; frame(s, 2, true);
  title(s, "One weekend, one broken fridge", true);
  s.addText("14 °C", { x: 0.6, y: 1.6, w: 4.2, h: 1.6, fontFace: H, fontSize: 96, bold: true, color: C.red, margin: 0 });
  s.addText("peak in cold room 2: about 4 hours\nabove 8 °C, and nobody knew", { x: 0.6, y: 3.2, w: 4.2, h: 0.9, fontFace: B, fontSize: 20, color: C.white, margin: 0 });
  const steps = [
    ["Saturday 03:05", "The compressor of cold room 2 fails. Nobody is in the building."],
    ["Monday 07:30", "Practice Gütersloh 3 orders 40 packs of insulin pens. The old system says: 100 in stock."],
    ["Monday 08:00", "Anshpreet picks them. They are shipped."],
    ["Tuesday", "The practice calls Roberto: the pens were warm. Every patient must be called back."],
  ];
  steps.forEach(([t, d], i) => {
    const y = 1.65 + i * 1.2;
    s.addShape(p.ShapeType.ellipse, { x: 5.4, y: y + 0.08, w: 0.32, h: 0.32, fill: { color: i === 3 ? C.red : C.blue } });
    if (i < 3) s.addShape(p.ShapeType.line, { x: 5.56, y: y + 0.42, w: 0, h: 0.86, line: { color: "52708F", width: 2 } });
    s.addText(t, { x: 6.0, y, w: 6.6, h: 0.4, fontFace: H, fontSize: 18, bold: true, color: i === 3 ? "FF8A98" : "BFD3E6", margin: 0 });
    s.addText(d, { x: 6.0, y: y + 0.42, w: 6.6, h: 0.6, fontFace: B, fontSize: 16, color: C.white, margin: 0 });
  });
  s.addNotes("Anshpreet (narrator): Picture a normal weekend without our system. Saturday, 3 a.m.: the compressor of cold room 2 fails. Up to 14 degrees, about four hours above 8, and nobody is in the building. On Monday, Practice Gütersloh 3 orders 40 packs of insulin pens. The old system says there are 100, so the picker takes them and they are shipped.\nOn Tuesday the practice calls our quality manager: the pens were warm. Now every patient who got one has to be called. Spoiled insulin left the building, and nobody knew.\nNow let's play the same weekend again, this time with ShelfWise.");
}

// 3 Live demo holding slide -------------------------------------------------
{
  const s = p.addSlide(); s.background = { color: C.frost }; frame(s, 3);
  title(s, "The same weekend, with ShelfWise", false, "Live on the other screen: Saturday 03:05 to Monday 15:00");
  const cast = [
    ["Leviscus", "Inventory planner", "sees the gap, orders new stock", C.blue],
    ["Erick", "Receiving clerk", "books the emergency delivery", C.blue],
    ["Anshpreet", "Warehouse picker", "picks first expiring first, never held stock", C.blue],
    ["Roberto", "Quality manager", "destroys or releases held stock", C.red],
  ];
  cast.forEach(([n, r, d, col], i) => {
    const x = 0.6 + i * 3.1;
    s.addShape(p.ShapeType.rect, { x, y: 2.2, w: 2.85, h: 2.6, fill: { color: C.white }, line: { color: C.line, width: 1 } });
    s.addShape(p.ShapeType.rect, { x, y: 2.2, w: 0.12, h: 2.6, fill: { color: col } });
    s.addText(n, { x: x + 0.3, y: 2.4, w: 2.4, h: 0.5, fontFace: H, fontSize: 22, bold: true, color: C.navy, margin: 0 });
    s.addText(r, { x: x + 0.3, y: 2.9, w: 2.4, h: 0.4, fontFace: B, fontSize: 15, bold: true, color: col, margin: 0 });
    s.addText(d, { x: x + 0.3, y: 3.4, w: 2.4, h: 1.2, fontFace: B, fontSize: 15, color: C.ink, margin: 0, valign: "top" });
  });
  s.addShape(p.ShapeType.rect, { x: 0.6, y: 5.2, w: 12.15, h: 1.2, fill: { color: C.ice } });
  s.addText([
    { text: "Ian ", options: { bold: true, color: C.navy } },
    { text: "drives the demo screen. ", options: { color: C.ink } },
    { text: "The cold-room sensor ", options: { bold: true, color: C.navy } },
    { text: "sends a reading every 5 minutes; nobody has to be awake.", options: { color: C.ink } },
  ], { x: 0.9, y: 5.35, w: 11.6, h: 0.9, fontFace: B, fontSize: 17, margin: 0, valign: "middle" });
  s.addNotes("Stays on Screen 1 during both stories (1:00 to 6:30). The demo runs on Screen 2.");
}

// 4 Architecture ------------------------------------------------------------
{
  const s = p.addSlide(); s.background = { color: C.white }; frame(s, 4);
  title(s, "One file, one machine, works offline", false, "Why: a cold chain cannot depend on the internet");
  const boxes = [
    ["Generator", "seed 42, small and full\nplanted answers", C.grey],
    ["Raw CSV files", "deliveries, picks,\nsensor readings, orders", C.grey],
    ["ingest.py", "checks every file first,\nUPSERT, bound parameters", C.blue],
    ["shelfwise.db", "SQLite: 14 tables,\n7 triggers, WAL", C.navy],
    ["Datasette", "dashboard, screens\nand forms = SQL", C.green],
  ];
  boxes.forEach(([t, d, col], i) => {
    const x = 0.6 + i * 2.5;
    s.addShape(p.ShapeType.rect, { x, y: 2.3, w: 2.15, h: 2.0, fill: { color: col } });
    s.addText(t, { x: x + 0.1, y: 2.45, w: 1.95, h: 0.5, fontFace: H, fontSize: 18, bold: true, color: C.white, align: "center", margin: 0 });
    s.addText(d, { x: x + 0.1, y: 3.0, w: 1.95, h: 1.1, fontFace: B, fontSize: 13.5, color: C.white, align: "center", margin: 0, valign: "top" });
    if (i < 4) s.addShape(p.ShapeType.rightArrow, { x: x + 2.18, y: 3.1, w: 0.3, h: 0.4, fill: { color: C.line } });
  });
  const facts = [
    ["~30 s", "to build the full dataset: 118,000 stock movements and 64,000 sensor readings"],
    ["0", "`database is locked` with 4 writers\nat once (WAL + 5 s busy timeout)"],
    ["0", "rows half-loaded from a damaged\nfile: everything is checked first"],
  ];
  facts.forEach(([n, d], i) => {
    const x = 0.6 + i * 4.1;
    s.addShape(p.ShapeType.rect, { x, y: 4.8, w: 3.85, h: 1.55, fill: { color: C.frost }, line: { color: C.line, width: 1 } });
    s.addText(n, { x: x + 0.25, y: 4.9, w: 3.4, h: 0.7, fontFace: H, fontSize: 34, bold: true, color: C.red, margin: 0 });
    s.addText(d.replace(/`/g, "").replace(/\n/g, " "), { x: x + 0.25, y: 5.6, w: 3.4, h: 0.65, fontFace: B, fontSize: 13, color: C.ink, margin: 0, valign: "top" });
  });
  s.addNotes("Chengpu: Everything you saw being refused or allowed was decided by the database itself, not by the interface. The interface is Datasette: every screen is a SQL query with bound parameters, and the forms simply insert or update.");
}

// 5 Triggers ----------------------------------------------------------------
{
  const s = p.addSlide(); s.background = { color: C.white }; frame(s, 5);
  title(s, "The database says no", false, "Rules live in SQLite triggers, so no screen can skip them");
  const rules = [
    ["Excursion", "7 readings in 30 min outside the product's own range open one hold per batch AND room", C.red],
    ["Held pick", "A pick on held stock is refused", C.red],
    ["Quality only", "Only staff with the quality role close a hold, with a reason", C.blue],
    ["Destroy first", "A hold closes as destroyed only after the destruction is booked", C.blue],
    ["Audit", "Every open and close writes who, when and why", C.green],
  ];
  rules.forEach(([t, d, col], i) => {
    const y = 1.95 + i * 0.95;
    s.addShape(p.ShapeType.ellipse, { x: 0.6, y: y + 0.05, w: 0.5, h: 0.5, fill: { color: col } });
    s.addText(String(i + 1), { x: 0.6, y: y + 0.05, w: 0.5, h: 0.5, fontFace: H, fontSize: 16, bold: true, color: C.white, align: "center", valign: "middle", margin: 0 });
    s.addText(t, { x: 1.3, y, w: 4.6, h: 0.35, fontFace: H, fontSize: 17, bold: true, color: C.navy, margin: 0 });
    s.addText(d, { x: 1.3, y: y + 0.36, w: 4.7, h: 0.5, fontFace: B, fontSize: 13, color: C.ink, margin: 0, valign: "top" });
  });
  const code = [
    "CREATE TRIGGER trg_no_held_pick",
    "BEFORE INSERT ON stock_movement",
    "WHEN NEW.kind = 'pick' AND NEW.qty < 0",
    " AND EXISTS (SELECT 1 FROM quarantine_hold",
    "     WHERE batch_id    = NEW.batch_id",
    "       AND location_id = NEW.location_id",
    "       AND to_ts IS NULL)",
    "BEGIN",
    "  SELECT RAISE(ABORT,",
    "   'Cannot pick stock under active quarantine hold');",
    "END;",
  ].join("\n");
  s.addShape(p.ShapeType.rect, { x: 6.5, y: 1.95, w: 6.25, h: 4.6, fill: { color: C.navy } });
  s.addText(code, { x: 6.75, y: 2.1, w: 5.9, h: 3.9, fontFace: "Consolas", fontSize: 14, color: "E6EEF6", margin: 0, valign: "top" });
  s.addText("integrity/cold-chain.sql (simplified)", { x: 6.75, y: 6.05, w: 5.8, h: 0.35, fontFace: B, fontSize: 11, italic: true, color: "9FB3C8", margin: 0 });
  s.addNotes("Chengpu: Five cold-chain triggers. The excursion trigger counts seven readings in 30 minutes outside the product's own range, then opens one hold per batch and room, never per whole batch. The held-pick trigger refuses a pick on held stock. Only staff with the quality role can close a hold, only with a reason, and only after destruction is booked. Every open and close writes an audit row.");
}

// 6 ER diagram (docs/slides/er-diagram.mmd, relationships of schema/er-diagram.md)
{
  const s = p.addSlide(); s.background = { color: C.white }; frame(s, 6);
  title(s, "The ER model", false, "14 tables; every line is a foreign key in schema.sql");
  const path = require("path");
  // image 3000 x 1602 px
  const h = 5.35, w = h * 3000 / 1602;
  s.addImage({ path: path.join(__dirname, "er-diagram.png"), x: (13.333 - w) / 2 + 0.1, y: 1.6, w, h });
  s.addNotes("Smit (or Erick if asked): the ER model. Batch and location meet in stock_movement (the ledger) and in quarantine_hold (per batch AND room). Orders: customer_order, order_line, allocation. order_status_transition is a rule table the status trigger reads.");
}

// 7 Data model --------------------------------------------------------------
{
  const s = p.addSlide(); s.background = { color: C.frost }; frame(s, 7);
  title(s, "14 tables, one fact in one place", false, "13 tables in third normal form, one exception on purpose");
  const groups = [
    ["Catalogue", ["product", "supplier", "batch"], C.grey],
    ["Stock", ["location", "stock_movement (ledger)"], C.blue],
    ["Cold chain", ["sensor_reading", "quarantine_hold"], C.red],
    ["Orders", ["customer", "customer_order", "order_line", "allocation", "order_status_transition"], C.green],
    ["People and audit", ["staff", "audit_log"], C.navy],
  ];
  groups.forEach(([g, ts, col], i) => {
    const x = 0.6 + i * 2.45;
    s.addShape(p.ShapeType.rect, { x, y: 2.0, w: 2.25, h: 0.5, fill: { color: col } });
    s.addText(g, { x, y: 2.0, w: 2.25, h: 0.5, fontFace: H, fontSize: 15, bold: true, color: C.white, align: "center", valign: "middle", margin: 0 });
    s.addShape(p.ShapeType.rect, { x, y: 2.5, w: 2.25, h: 2.2, fill: { color: C.white }, line: { color: C.line, width: 1 } });
    s.addText(ts.map((t) => ({ text: t, options: { breakLine: true, fontSize: t.length > 20 ? 10.5 : 12 } })), {
      x: x + 0.12, y: 2.6, w: 2.08, h: 2.0, fontFace: "Consolas", fontSize: 12, color: C.ink, margin: 0, valign: "top", paraSpaceAfter: 4 });
  });
  const why = [
    ["Stock is a ledger, not a number", "Every delivery, pick and destruction is a row with who and when; stock = SUM(qty)."],
    ["Quarantine per batch AND room", "A lot split between two rooms: only the warm part is blocked."],
    ["One exception, enforced", "allocation repeats product_id so a foreign key checks that the batch is the ordered product."],
  ];
  why.forEach(([t, d], i) => {
    const x = 0.6 + i * 4.1;
    s.addText(t, { x, y: 5.0, w: 3.85, h: 0.4, fontFace: H, fontSize: 16, bold: true, color: C.navy, margin: 0 });
    s.addText(d, { x, y: 5.42, w: 3.85, h: 0.9, fontFace: B, fontSize: 13.5, color: C.ink, margin: 0, valign: "top" });
  });
  s.addNotes("Smit: 14 tables. Thirteen are in third normal form; allocation repeats the product on purpose, checked by a foreign key. Stock is not a number we overwrite: it is a ledger of movements, so every pick, delivery and destruction is a row with who and when. Quarantine lives in one table, per batch and room. Denormalizing would put the same fact in two places, and in a cold chain the two places will disagree.");
}

// 7 Proof -------------------------------------------------------------------
{
  const s = p.addSlide(); s.background = { color: C.white }; frame(s, 8);
  title(s, "We know the answers are right", false, "Seeded data with planted answers, checked by test scripts");
  const stats = [
    ["40", "packs of insulin short after the excursion: the planted answer, every build", C.red],
    ["96", "holds open automatically, each with one audit row", C.red],
    ["67", "constraint tests: every key and CHECK refuses bad data", C.blue],
    ["9/9", "injection attempts blocked: bound parameters return nothing", C.blue],
    ["0", "locks with 4 writers at once, about 100 times our busiest minute", C.green],
    ["8.6x", "faster shortage query with one covering index (median of 5 runs: 256 to 30 ms)", C.green],
  ];
  stats.forEach(([n, d, col], i) => {
    const x = 0.6 + (i % 3) * 4.1, y = 2.0 + Math.floor(i / 3) * 2.25;
    s.addShape(p.ShapeType.rect, { x, y, w: 3.85, h: 2.0, fill: { color: C.frost }, line: { color: C.line, width: 1 } });
    s.addShape(p.ShapeType.rect, { x, y, w: 3.85, h: 0.1, fill: { color: col } });
    s.addText(n, { x: x + 0.25, y: y + 0.25, w: 3.4, h: 0.85, fontFace: H, fontSize: 40, bold: true, color: col, margin: 0 });
    s.addText(d, { x: x + 0.25, y: y + 1.1, w: 3.4, h: 0.8, fontFace: B, fontSize: 13.5, color: C.ink, margin: 0, valign: "top" });
  });
  s.addNotes("Chanbopha: Our shortage list is one query: released, not expired, not held, minus what is already reserved. And we measured it: the full dataset loads in about 30 seconds; damaged files are refused before anything is written; four writers at once gave zero database-is-locked with WAL; one covering index made the shortage query 8.6 times faster; nine injection attempts against bound parameters returned nothing.");
}

// 8 What we did not show ----------------------------------------------------
{
  const s = p.addSlide(); s.background = { color: C.frost }; frame(s, 9);
  title(s, "What we did not show you", false, "Built or decided, but not in the 10 minutes");
  const left = [
    ["Order lifecycle", "picking an order books its movements in one transaction (the demo form books the movement only)"],
    ["Expiry rule", "a lot that expires on or before the day is never safe stock"],
    ["Recall and expiry queries", "who received a lot; what expires soon"],
    ["Benchmark", "stored stock reads 4.8x faster; we kept it calculated so it never drifts from its history"],
  ];
  const right = [
    ["No logins", "the interface has no accounts: the 'who' field is typed, the database only checks its role"],
    ["No real sensors", "seeded readings in the same format as a real feed"],
    ["One warehouse", "several rooms, no purchasing, prices or transport"],
    ["No backup test yet", "the export and a tested restore are on our list"],
  ];
  [[left, 0.6, "Also in the system", C.green], [right, 6.85, "Limits we chose", C.red]].forEach(([items, x, head, col]) => {
    s.addText(head, { x, y: 1.95, w: 5.9, h: 0.45, fontFace: H, fontSize: 20, bold: true, color: col, margin: 0 });
    items.forEach(([t, d], i) => {
      const y = 2.55 + i * 1.05;
      s.addShape(p.ShapeType.rect, { x, y, w: 0.1, h: 0.85, fill: { color: col } });
      s.addText(t, { x: x + 0.3, y, w: 5.5, h: 0.38, fontFace: H, fontSize: 16, bold: true, color: C.navy, margin: 0 });
      s.addText(d, { x: x + 0.3, y: y + 0.38, w: 5.5, h: 0.5, fontFace: B, fontSize: 13.5, color: C.ink, margin: 0, valign: "top" });
    });
  });
  s.addNotes("Leviscus reads two items, for example the order lifecycle and the missing logins.");
}

// 9 Team --------------------------------------------------------------------
{
  const s = p.addSlide(); s.background = { color: C.navy }; frame(s, 10, true);
  title(s, "The team", true);
  const team = [
    ["Roberto Navia Guillen", "Product Owner: story, data generator, ingestion, reliability, concurrency"],
    ["Leviscus Njeru", "Process keeper: coordination, decisions, report, independent verification"],
    ["Erick Liebisch", "Main database designer: schema, constraints, ER model, constraint tests"],
    ["Anshpreet Singh", "Order integrity: status rules, picking, first expiring first out"],
    ["Chengpu Li", "Cold-chain integrity: excursion, quarantine and audit triggers"],
    ["Smit Vekariya", "Queries: safe-stock definition, shortage query, indexes, security"],
    ["Chanbopha Rin", "Benchmark: calculated versus stored stock"],
    ["Ian Okach", "Interface: Datasette dashboard and screens, demo driver"],
  ];
  team.forEach(([n, d], i) => {
    const x = 0.6 + (i % 2) * 6.2, y = 1.6 + Math.floor(i / 2) * 1.25;
    s.addShape(p.ShapeType.rect, { x, y, w: 5.9, h: 1.05, fill: { color: "1D3557" } });
    s.addShape(p.ShapeType.rect, { x, y, w: 0.1, h: 1.05, fill: { color: i === 0 ? C.red : C.blue } });
    s.addText(n, { x: x + 0.3, y: y + 0.1, w: 5.5, h: 0.4, fontFace: H, fontSize: 17, bold: true, color: C.white, margin: 0 });
    s.addText(d, { x: x + 0.3, y: y + 0.5, w: 5.5, h: 0.45, fontFace: B, fontSize: 13, color: "BFD3E6", margin: 0 });
  });
  s.addText("github.com/shelfwise-medical/shelfwise-db", { x: 6.8, y: 6.95, w: 6.0, h: 0.35, fontFace: B, fontSize: 13, color: "BFD3E6", align: "right", margin: 0 });
  s.addNotes("Leviscus: ... and the team that built it. Thank you. Questions?");
}

p.writeFile({ fileName: out }).then((f) => console.log("written " + f));
