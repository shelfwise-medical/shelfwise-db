// Datasette 0.65 does not show the title and description of a writable canned query on its
// form page. This adds them, and folds the SQL behind "Show SQL" so the audience sees the form.
// The texts must match the titles in interface/metadata.yml (docs/playbook.md uses these forms).
(function () {
  const FORMS = {
    sensor_feed: ["Sensor feed: send cold-room readings",
      "One reading every 5 minutes from one time to another. If a cold-chain product is out of its range for 30 minutes, the excursion trigger opens a quarantine hold for every batch in that room."],
    record_pick: ["Record a pick (Anshpreet)",
      "Takes stock out of one room for an order. Refused if the stock is under a quarantine hold or if there is not enough stock."],
    register_lot: ["Register a new lot (Erick)",
      "Product, lot number from the label, expiry date and supplier. Registering the same lot twice changes nothing."],
    book_delivery: ["Book a delivery into a room (Erick)",
      "The delivery note number is the key: if the same note is sent twice, the second booking is absorbed (0 rows affected)."],
    record_destruction: ["Destroy the held stock of a lot in a room (Roberto)",
      "Books a destruction movement for all stock of one lot in one room. Needed before a hold can be closed as destroyed."],
    close_hold: ["Close a quarantine hold: released or destroyed (quality only)",
      "Only staff with the quality role may close a hold, and only with an assessment reason."],
  };
  const name = decodeURIComponent(location.pathname.split("/").filter(Boolean).pop() || "");
  const form = FORMS[name];
  if (!form) return;
  document.addEventListener("DOMContentLoaded", function () {
    const h1 = document.querySelector("h1");
    if (h1) {
      h1.textContent = form[0];
      const p = document.createElement("p");
      p.className = "sw-form-description";
      p.textContent = form[1];
      h1.after(p);
    }
    const sql = document.querySelector("pre.wrapped-sql, pre");
    if (sql) {
      const details = document.createElement("details");
      const summary = document.createElement("summary");
      summary.textContent = "Show SQL";
      sql.before(details);
      details.append(summary, sql);
    }
    const heading = Array.from(document.querySelectorAll("h3")).find(
      (el) => el.textContent.startsWith("Custom SQL query"));
    if (heading) heading.remove();
  });
})();
