(() => {
  const queryHref = (path, params, number) => {
    const query = new URLSearchParams(params).toString();
    return `${path}${query ? `?${query}` : ""}#fair-step-${number}`;
  };

  const steps = [
    {
      number: 1,
      act: 1,
      title: "Send the cold-room readings",
      role: "Sensor system",
      cue: "The first out-of-range sample is at 03:05. Seven consecutive five-minute readings confirm the excursion at 03:35; the hold is effective from 03:05.",
      outcome: "Readings recorded; the database confirms the excursion after the seventh sample.",
      kind: "info",
      href: queryHref("/shelfwise/sensor_feed", {
        room: "Cold room 2",
        from_ts: "2026-03-14T03:05:00",
        to_ts: "2026-03-14T06:55:00",
        temp_c: "14.0",
      }, 1),
    },
    {
      number: 2,
      act: 1,
      title: "Inspect the quarantine queue",
      role: "Quality manager",
      cue: "Open the queue and read the row count; each row represents a held batch in a room.",
      outcome: "This counts open batch-and-room holds, not separate temperature excursions.",
      kind: "info",
      href: "/shelfwise/quarantine_queue?product_id=&_hide_sql=1#fair-step-2",
    },
    {
      number: 3,
      act: 2,
      title: "Check the insulin pick list",
      role: "Warehouse picker",
      cue: "The original insulin lot is visible but marked HELD, so it is not eligible to pick.",
      outcome: "The held lot remains unavailable for fulfilment.",
      kind: "blocked",
      href: "/shelfwise/pick_list?product_id=1&as_of_date=2026-03-16&_hide_sql=1#fair-step-3",
    },
    {
      number: 4,
      act: 2,
      title: "Attempt the unsafe pick",
      role: "Warehouse picker · demo identity",
      cue: "Try to pick 40 pens from the held lot to demonstrate that the database rule is enforced.",
      outcome: "Pick rejected. No stock movement is written.",
      kind: "blocked",
      href: queryHref("/shelfwise/record_pick", {
        lot_no: "L001-01",
        room: "Cold room 2",
        qty: "40",
        ts: "2026-03-16T07:45:00",
        pick_ref: "PCK-3000-1",
        picked_by: "Anshpreet",
      }, 4),
    },
    {
      number: 5,
      act: 3,
      title: "Review the planner dashboard",
      role: "Inventory planner",
      cue: "The seeded playbook shows 17 products in shortage, 9 cold-chain shortages, and a 40-pack insulin glargine deficit.",
      outcome: "These are the dashboard's reference-date figures before the replacement delivery.",
      kind: "info",
      href: "/shelfwise#fair-step-5",
    },
    {
      number: 6,
      act: 3,
      title: "Inspect the insulin shortage",
      role: "Inventory planner",
      cue: "Open the shortage query to show insulin glargine's 40-unit deficit before replenishment.",
      outcome: "The shortage list is read-only and uses the selected reference date.",
      kind: "info",
      href: "/shelfwise/shortage_list?as_of_date=2026-03-16&_hide_sql=1#fair-step-6",
    },
    {
      number: 7,
      act: 4,
      title: "Register the replacement lot",
      role: "Receiving clerk · demo identity",
      cue: "Register lot WP-INS-0316 from Weser Pharma, expiring 31 March 2027.",
      outcome: "A new batch record is created; this demo does not record a purchase order.",
      kind: "success",
      href: queryHref("/shelfwise/register_lot", {
        product_id: "1",
        lot_no: "WP-INS-0316",
        expiry_date: "2027-03-31",
        supplier: "Weser Pharma GmbH",
      }, 7),
    },
    {
      number: 8,
      act: 4,
      title: "Book the replacement delivery",
      role: "Receiving clerk · demo identity",
      cue: "Register WP-INS-0316 in Step 07 first. Run this form once to book 100 pens, then run it again to verify the duplicate is ignored before Step 09.",
      outcome: "The receipt adds 100 pens before the later 40-pen pick.",
      kind: "success",
      href: queryHref("/shelfwise/book_delivery", {
        lot_no: "WP-INS-0316",
        room: "Cold room 1",
        qty: "100",
        ts: "2026-03-16T14:00:00",
        delivery_note: "DN-WP-0316-01",
        booked_by: "Erick",
      }, 8),
    },
    {
      number: 9,
      act: 4,
      title: "Verify the duplicate delivery",
      role: "Receiving clerk · demo identity",
      cue: "Resend the same delivery note, then inspect stock by room.",
      outcome: "The duplicate booking affects 0 rows; the ledger still contains 100 received pens, not 200.",
      kind: "success",
      href: "/shelfwise/stock_by_location?product_id=1&_hide_sql=1#fair-step-9",
    },
    {
      number: 10,
      act: 4,
      title: "Recheck the insulin pick list",
      role: "Warehouse picker",
      cue: "The replacement lot in Cold room 1 is PICK; the original lot in Cold room 2 remains HELD.",
      outcome: "The picker can choose safe replacement stock without releasing the affected lot.",
      kind: "info",
      href: "/shelfwise/pick_list?product_id=1&as_of_date=2026-03-16&_hide_sql=1#fair-step-10",
    },
    {
      number: 11,
      act: 4,
      title: "Pick from the replacement lot",
      role: "Warehouse picker · demo identity",
      cue: "Pick 40 pens from WP-INS-0316 in Cold room 1.",
      outcome: "The pick is recorded; 60 replacement pens remain after this movement.",
      kind: "success",
      href: queryHref("/shelfwise/record_pick", {
        lot_no: "WP-INS-0316",
        room: "Cold room 1",
        qty: "40",
        ts: "2026-03-16T14:30:00",
        pick_ref: "PCK-3000-1",
        picked_by: "Anshpreet",
      }, 11),
    },
    {
      number: 12,
      act: 5,
      title: "Attempt an unauthorized release",
      role: "Receiving clerk · demo identity",
      cue: "Erick attempts to close the insulin hold as released.",
      outcome: "The database rejects the close because only quality staff may decide a hold outcome.",
      kind: "blocked",
      href: queryHref("/shelfwise/close_hold", {
        lot_no: "L001-01",
        room: "Cold room 2",
        outcome: "released",
        reason: "Looks fine to me",
        ts: "2026-03-16T15:00:00",
        closed_by: "Erick",
      }, 12),
    },
    {
      number: 13,
      act: 5,
      title: "Record destruction",
      role: "Quality manager · demo identity",
      cue: "Roberto records destruction of the unsafe insulin stock before closing its hold.",
      outcome: "The stock ledger records the destruction movement.",
      kind: "success",
      href: queryHref("/shelfwise/record_destruction", {
        lot_no: "L001-01",
        room: "Cold room 2",
        ts: "2026-03-16T15:00:00",
        destruction_ref: "DES-L001-01-CR2",
        destroyed_by: "Roberto",
      }, 13),
    },
    {
      number: 14,
      act: 5,
      title: "Close the insulin hold as destroyed",
      role: "Quality manager · demo identity",
      cue: "Close the hold only after destruction has been recorded, with the assessment reason.",
      outcome: "The hold closes and the decision is audited.",
      kind: "success",
      href: queryHref("/shelfwise/close_hold", {
        lot_no: "L001-01",
        room: "Cold room 2",
        outcome: "destroyed",
        reason: "4 h at 14 C; insulin not stable above 8 C: destroyed",
        ts: "2026-03-16T15:00:00",
        closed_by: "Roberto",
      }, 14),
    },
    {
      number: 15,
      act: 5,
      title: "Compare the split tetanus lot",
      role: "Quality manager",
      cue: "The same lot is held in Cold room 2 but remains PICK in Cold room 1.",
      outcome: "The hold is location-specific, not a whole-batch ban.",
      kind: "info",
      href: "/shelfwise/pick_list?product_id=48&as_of_date=2026-03-16&_hide_sql=1#fair-step-15",
    },
    {
      number: 16,
      act: 5,
      title: "Release eligible tetanus stock",
      role: "Quality manager · demo identity",
      cue: "Confirm Step 15 shows L048-05 as HELD in Cold room 2, then release it as Roberto. If this reports 0 rows, reset the full demo database and replay Step 01 to create the hold.",
      outcome: "The released lot becomes eligible in that room; the decision is audited.",
      kind: "success",
      href: queryHref("/shelfwise/close_hold", {
        lot_no: "L048-05",
        room: "Cold room 2",
        outcome: "released",
        reason: "Stability data: stable up to 25 C for 72 h; 4 h at 14 C is within the limit",
        ts: "2026-03-16T15:05:00",
        closed_by: "Roberto",
      }, 16),
    },
    {
      number: 17,
      act: 5,
      title: "Review the audit trail",
      role: "Quality manager",
      cue: "Trace the sensor system's hold opening and Roberto's destruction and release decisions.",
      outcome: "The audit records who acted, when, and why.",
      kind: "info",
      href: "/shelfwise/audit_trail?lot_no=&_hide_sql=1#fair-step-17",
    },
  ];

  const acts = [
    {
      number: 1,
      title: "The excursion makes stock unsafe",
      summary: "An on-hand total alone cannot say whether stock is safe. The database must connect temperature history to the exact batch and room affected.",
      flow: ["14 °C reading", "7 out-of-range samples / 30 min", "Open a batch-and-room hold"],
      firstStep: 1,
      lastStep: 2,
    },
    {
      number: 2,
      title: "A database rule blocks the unsafe pick",
      summary: "A warning on screen is not enough. The check runs when a movement is written, so bypassing the interface cannot ship held stock.",
      flow: ["40-pen pick submitted", "Trigger checks for an open hold", "Reject; write no movement"],
      firstStep: 3,
      lastStep: 4,
    },
    {
      number: 3,
      title: "The planner sees the real shortage",
      summary: "The old lot still has 100 pens on the ledger, but held stock is not usable stock. The shortage query excludes it from eligible inventory.",
      flow: ["100 affected pens on ledger", "Exclude held stock from supply", "Show the 40-pen gap"],
      firstStep: 5,
      lastStep: 6,
    },
    {
      number: 4,
      title: "The ledger restores safe fulfilment",
      summary: "We record a replacement lot and receipt instead of editing the unsafe stock balance. The delivery-note key absorbs a duplicate; the picker uses the safe room.",
      flow: ["Receive 100 safe pens", "Ignore a repeated delivery note", "Pick 40; 60 remain"],
      firstStep: 7,
      lastStep: 11,
    },
    {
      number: 5,
      title: "Quality resolves the hold and leaves evidence",
      summary: "The close rule checks that the submitted staff record has the quality role; this demo does not authenticate names. Destruction is recorded before closure, and decisions are audited per batch and room.",
      flow: ["Reject a non-quality role", "Record destruction first", "Audit the quality decision"],
      firstStep: 12,
      lastStep: 17,
    },
  ];

  const timeline = [
    {
      time: "Saturday · 03:05",
      title: "First unsafe sample",
      description: "The sensor records 14.0 °C, above the insulin storage range.",
      kind: "warning",
    },
    {
      time: "Saturday · 03:35",
      title: "Excursion confirmed",
      description: "Seven consecutive samples confirm the event; holds open with an effective start of 03:05.",
      kind: "critical",
    },
    {
      time: "Monday · 07:45",
      title: "Unsafe pick blocked",
      description: "The held insulin cannot be picked for the 40-pen order.",
      kind: "blocked",
    },
    {
      time: "Monday · 14:00",
      title: "Replacement received",
      description: "100 pens are booked into Cold room 1 before the replacement pick.",
      kind: "success",
    },
    {
      time: "Monday · 15:00",
      title: "Quality decision recorded",
      description: "Unsafe insulin is destroyed; eligible tetanus stock is released and audited.",
      kind: "info",
    },
  ];

  const api = { steps, acts, timeline };
  window.ShelfWiseFairMode = api;

  function makeElement(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;
    return node;
  }

  function stepNumberFromHash() {
    const match = location.hash.match(/^#fair-step-(\d+)$/);
    if (!match) return null;
    const number = Number(match[1]);
    return steps.some((step) => step.number === number) ? number : null;
  }

  function stepNumberFromSession() {
    const storedNumber = Number(sessionStorage.getItem("sw-fair-step"));
    const step = steps.find((candidate) => candidate.number === storedNumber);
    if (!step) return null;
    const stepPath = new URL(step.href, location.origin).pathname;
    return stepPath === location.pathname ? storedNumber : null;
  }

  function renderTimeline(container) {
    const list = makeElement("ol", "sw-fair-timeline");
    for (const event of timeline) {
      const item = makeElement("li", `sw-fair-event sw-fair-event-${event.kind}`);
      item.append(
        makeElement("span", "sw-fair-event-time", event.time),
        makeElement("strong", "sw-fair-event-title", event.title),
        makeElement("span", "sw-fair-event-description", event.description)
      );
      list.append(item);
    }
    container.replaceChildren(list);
  }

  function renderActs(container, currentNumber) {
    const story = container.closest(".sw-fair-story");
    if (story) {
      const heading = story.querySelector(".sw-panel-heading h3");
      const caption = story.querySelector(".sw-panel-heading .sw-chart-caption");
      const panelHeading = story.querySelector(".sw-panel-heading");
      if (heading) heading.textContent = "From unsafe stock to safe recovery";
      if (caption) caption.textContent = "Each act explains a database safeguard; steps open demo screens";
      if (panelHeading && !story.querySelector(".sw-fair-story-intro")) {
        panelHeading.after(makeElement(
          "p",
          "sw-fair-story-intro",
          "The underlying issue is a data-integrity gap: an on-hand quantity alone does not say whether stock is safe to pick. The database now detects the risk, blocks unsafe movements, and records the recovery. The 17-step play requires the full demo database from demo/prepare.py; the regular small database lacks Cold room 1, lot L048-05 and demo staff."
        ));
      }
    }

    container.replaceChildren();
    for (const act of acts) {
      const section = makeElement("section", "sw-fair-act");
      section.append(
        makeElement("p", "sw-eyebrow", `Act ${act.number}`),
        makeElement("h3", "", act.title)
      );
      section.append(makeElement("p", "sw-fair-act-summary", act.summary));
      const flow = makeElement("ol", "sw-fair-act-flow");
      flow.setAttribute("aria-label", `Database response in act ${act.number}`);
      for (const stage of act.flow) {
        flow.append(makeElement("li", "", stage));
      }
      section.append(flow);
      const list = makeElement("ol", "sw-fair-step-list");
      for (const step of steps.filter((candidate) => candidate.act === act.number)) {
        const item = makeElement("li", `sw-fair-step-item sw-fair-step-${step.kind}`);
        const link = makeElement("a", "sw-fair-step-link");
        link.href = step.href;
        if (step.number === currentNumber) link.setAttribute("aria-current", "step");
        link.append(
          makeElement("span", "sw-fair-step-number", String(step.number).padStart(2, "0")),
          makeElement("span", "sw-fair-step-title", step.title),
          makeElement("span", "sw-fair-step-role", step.role)
        );
        item.append(link);
        list.append(item);
      }
      section.append(list);
      container.append(section);
    }
  }

  function renderCurrentStep(container, step) {
    const statusLabel = step.kind === "blocked"
      ? "Expected outcome · blocked"
      : step.kind === "success"
        ? "Expected outcome · recorded"
        : "Presentation cue";
    const panel = makeElement("article", `sw-fair-current sw-fair-current-${step.kind}`);
    panel.append(
      makeElement("p", "sw-eyebrow", `Step ${String(step.number).padStart(2, "0")} · ${step.role}`),
      makeElement("h3", "", step.title),
      makeElement("p", "sw-fair-cue", step.cue),
      makeElement("p", "sw-fair-outcome-label", statusLabel),
      makeElement("p", "sw-fair-outcome", step.outcome)
    );
    const navigation = makeElement("nav", "sw-fair-page-nav");
    navigation.setAttribute("aria-label", "Fair Mode step navigation");
    const previous = steps.find((candidate) => candidate.number === step.number - 1);
    if (previous) {
      const link = makeElement("a", "sw-fair-page-link", `← Step ${String(previous.number).padStart(2, "0")}`);
      link.href = previous.href;
      navigation.append(link);
    }
    const open = makeElement("a", "sw-fair-open-screen", "Open this demo screen");
    open.href = step.href;
    navigation.append(open);
    const next = steps.find((candidate) => candidate.number === step.number + 1);
    if (next) {
      const link = makeElement(
        "a",
        "sw-fair-page-link",
        `Next step · ${String(next.number).padStart(2, "0")} →`
      );
      link.href = next.href;
      navigation.append(link);
    }
    panel.append(navigation);
    container.replaceChildren(panel);
  }

  function setDashboardMode(root, enabled, currentNumber) {
    const panel = document.getElementById("sw-fair-mode");
    const toggle = document.getElementById("sw-fair-mode-toggle");
    const summary = document.getElementById("sw-fair-current-step");
    const actsContainer = document.getElementById("sw-fair-acts");
    if (!panel || !toggle || !summary || !actsContainer) return;

    const stepNumber = currentNumber || 1;
    const currentStep = steps.find((step) => step.number === stepNumber);
    if (!currentStep) return;

    panel.hidden = !enabled;
    root.classList.toggle("is-fair-mode", enabled);
    if (enabled) {
      root.dataset.fairStep = String(stepNumber);
      toggle.textContent = "Return to operational dashboard";
      toggle.setAttribute("aria-expanded", "true");
      renderActs(actsContainer, stepNumber);
      renderCurrentStep(summary, currentStep);
      renderTimeline(document.getElementById("sw-fair-timeline"));
    } else {
      delete root.dataset.fairStep;
      toggle.textContent = "Start Fair Mode";
      toggle.setAttribute("aria-expanded", "false");
    }
  }

  function renderPageContext(step) {
    const heading = document.querySelector(".content h1");
    if (!heading || document.querySelector(".sw-fair-page-context")) return;

    const insulinRow = step.number === 6
      ? Array.from(document.querySelectorAll(".content table tbody tr")).find((row) => {
        const cells = row.querySelectorAll("td");
        return cells.length > 1
          && cells[0].textContent.trim() === "1"
          && cells[1].textContent.includes("Insulin glargine");
      })
      : null;
    const tetanusRows = step.number === 15
      ? Array.from(document.querySelectorAll(".content table tbody tr")).filter((row) => {
        const cells = row.querySelectorAll("td");
        return cells.length > 2
          && cells[1].textContent.trim() === "L048-05"
          && ["Cold room 1", "Cold room 2"].includes(cells[2].textContent.trim());
      })
      : [];
    const availableTetanusRow = tetanusRows.find((row) => row.querySelectorAll("td")[0].textContent.trim() === "PICK");
    const heldTetanusRow = tetanusRows.find((row) => row.querySelectorAll("td")[0].textContent.trim() === "HELD");
    const tetanusRowsReleased = step.number === 15
      && tetanusRows.length === 2
      && !heldTetanusRow
      && tetanusRows.every((row) => row.querySelectorAll("td")[0].textContent.trim() === "PICK");
    const qualityAuditRows = step.number === 17
      ? Array.from(document.querySelectorAll(".content table tbody tr")).filter((row) => {
        const cells = row.querySelectorAll("td");
        return cells.length > 7
          && cells[2].textContent.trim() === "Roberto"
          && cells[5].textContent.trim() === "Cold room 2"
          && cells[6].textContent.trim() === "open"
          && ((cells[4].textContent.trim() === "L001-01" && cells[7].textContent.trim() === "destroyed")
            || (cells[4].textContent.trim() === "L048-05" && cells[7].textContent.trim() === "released"));
      })
      : [];
    const context = makeElement("aside", `sw-fair-page-context sw-fair-current-${step.kind}`);
    context.setAttribute("aria-labelledby", "sw-fair-page-title");
    const eyebrow = makeElement(
      "p",
      "sw-eyebrow",
      `Fair Mode · Act ${step.act} · Step ${String(step.number).padStart(2, "0")} · ${step.role}`
    );
    const title = makeElement("h2", "", step.title);
    title.id = "sw-fair-page-title";
    let stepCue = step.cue;
    if (step.number === 6) {
      stepCue = insulinRow
        ? "Before replacement stock arrives, insulin glargine has a 40-unit deficit."
        : "After the replacement delivery, verify insulin glargine no longer appears in the shortage list.";
    } else if (step.number === 15 && availableTetanusRow && heldTetanusRow) {
      stepCue = "Compare the same lot in both rooms: Cold room 1 is PICK, while Cold room 2 is HELD.";
    } else if (tetanusRowsReleased) {
      stepCue = "The Cold room 2 hold has already been released; compare this screen before Step 16 to see HELD beside PICK.";
    } else if (step.number === 15) {
      stepCue = "The split tetanus lot should appear once in each room with different pick states.";
    } else if (step.number === 17 && qualityAuditRows.length > 0) {
      stepCue = "Roberto's recorded destruction and release decisions are highlighted.";
    }
    context.append(eyebrow, title, makeElement("p", "sw-fair-cue", stepCue));

    let queueRowCount = null;
    if (step.number === 2) {
      for (const resultHeading of document.querySelectorAll(".content h3")) {
        const match = resultHeading.textContent.match(/Custom SQL query returning\s+([\d,]+)\s+rows?/i);
        if (match) {
          queueRowCount = Number(match[1].replace(/,/g, ""));
          break;
        }
      }
    }

    const outcome = makeElement("div", "sw-fair-outcome-box");
    let outcomeLabel = step.number === 2
      ? "Current queue result"
      : step.kind === "blocked"
        ? "Expected blocked outcome"
        : step.kind === "success"
          ? "Expected recorded outcome"
          : "Presentation cue";
    let outcomeText = step.outcome;
    if (step.number === 2 && queueRowCount !== null) {
      outcomeText = `The table below shows ${queueRowCount} open batch-and-room hold${queueRowCount === 1 ? "" : "s"}. One temperature excursion can create holds for many batches, so this is not the number of separate excursions.`;
    } else if (step.number === 6) {
      outcomeLabel = "Current shortage result";
      outcomeText = insulinRow
        ? "Insulin glargine appears in the shortage list with a 40-unit deficit; its row is highlighted."
        : "Insulin glargine is absent from the current shortage results after replenishment.";
    } else if (step.number === 15) {
      outcomeLabel = "Current pick-list result";
      if (availableTetanusRow && heldTetanusRow) {
        outcomeText = "The highlighted rows show that only Cold room 2 is held; Cold room 1 remains available to pick.";
      } else if (tetanusRowsReleased) {
        outcomeText = "Both rows are PICK because the Cold room 2 hold has already been released. View this step before Step 16 to compare HELD and PICK.";
      } else {
        outcomeText = `Expected the split tetanus lot in both rooms; found ${tetanusRows.length} matching rows.`;
      }
    } else if (step.number === 17) {
      outcomeLabel = "Current audit result";
      outcomeText = `Found ${qualityAuditRows.length} of 2 expected Roberto disposition entries; matching rows are highlighted.`;
    }
    outcome.append(
      makeElement("strong", "sw-fair-outcome-label", outcomeLabel),
      makeElement("p", "sw-fair-outcome", outcomeText)
    );
    context.append(outcome);

    const systemMessage = document.querySelector(".message-error, .message-warning, .message-info");
    if (systemMessage && systemMessage.textContent.trim()) {
      const messageText = systemMessage.textContent.trim();
      const messageKind = ["error", "warning", "info"].find((kind) =>
        systemMessage.classList.contains(`message-${kind}`)
      ) || "info";
      let resultTitle = "System response";
      if (messageKind === "error" && messageText.includes("Cannot pick stock under active quarantine hold")) {
        resultTitle = "Pick rejected — patient safety protected";
      } else if (messageKind === "error" && messageText.includes("Only quality staff may close a quarantine hold")) {
        resultTitle = "Quality approval required";
      }

      const result = makeElement("section", `sw-fair-system-result sw-fair-system-${messageKind}`);
      result.setAttribute("role", messageKind === "error" ? "alert" : "status");
      result.append(
        makeElement("strong", "", resultTitle),
        makeElement("p", "", messageText)
      );
      context.append(result);
    }

    const navigation = makeElement("nav", "sw-fair-page-nav");
    navigation.setAttribute("aria-label", "Fair Mode step navigation");
    const previous = steps.find((candidate) => candidate.number === step.number - 1);
    const next = steps.find((candidate) => candidate.number === step.number + 1);
    if (previous) {
      const link = makeElement("a", "sw-fair-page-link", `← Step ${String(previous.number).padStart(2, "0")}`);
      link.href = previous.href;
      navigation.append(link);
    }
    const home = makeElement("a", "sw-fair-page-link sw-fair-page-home", "Fair Mode overview");
    home.href = `/shelfwise#fair-step-${step.number}`;
    navigation.append(home);
    if (next) {
      const link = makeElement(
        "a",
        "sw-fair-page-link",
        `Next step · ${String(next.number).padStart(2, "0")} →`
      );
      link.href = next.href;
      navigation.append(link);
    }
    const operational = makeElement("a", "sw-fair-page-link", "Operational dashboard");
    operational.href = "/shelfwise#operations";
    operational.addEventListener("click", () => sessionStorage.removeItem("sw-fair-step"));
    navigation.append(operational);
    context.append(navigation);
    heading.after(context);

    if (insulinRow) {
      insulinRow.classList.add("sw-fair-highlight-row");
      insulinRow.scrollIntoView({ block: "center" });
    }
    if (availableTetanusRow && heldTetanusRow) {
      availableTetanusRow.classList.add("sw-fair-pick-row");
      heldTetanusRow.classList.add("sw-fair-held-row");
      availableTetanusRow.scrollIntoView({ block: "center" });
    } else if (tetanusRows.length > 0 && tetanusRows[0]) {
      tetanusRows[0].scrollIntoView({ block: "center" });
    }
    if (qualityAuditRows.length > 0) {
      qualityAuditRows.forEach((row) => row.classList.add("sw-fair-highlight-row"));
      qualityAuditRows[0].scrollIntoView({ block: "center" });
    }
  }

  function initialize() {
    const root = document.querySelector(".shelfwise-dashboard");
    const resetMode = location.hash === "#operations";
    const currentNumber = location.hash === "#fair-mode" || resetMode
      ? null
      : stepNumberFromHash() || stepNumberFromSession();
    document.addEventListener("click", (event) => {
      const link = event.target.closest("a[href*='#fair-step-']");
      if (!link) return;
      const match = new URL(link.href).hash.match(/^#fair-step-(\d+)$/);
      if (match) sessionStorage.setItem("sw-fair-step", match[1]);
    });

    if (root) {
      const toggle = document.getElementById("sw-fair-mode-toggle");
      const enabled = !resetMode && (location.hash === "#fair-mode" || currentNumber !== null);
      setDashboardMode(root, enabled, currentNumber);
      toggle?.addEventListener("click", () => {
        if (root.classList.contains("is-fair-mode")) {
          sessionStorage.removeItem("sw-fair-step");
          location.hash = "#operations";
          setDashboardMode(root, false, 1);
        } else {
          location.hash = "#fair-mode";
          setDashboardMode(root, true, 1);
        }
      });
      window.addEventListener("hashchange", () => {
        const selected = stepNumberFromHash() || stepNumberFromSession();
        const active = location.hash !== "#operations" && (location.hash === "#fair-mode" || selected !== null);
        setDashboardMode(root, active, selected);
      });
      return;
    }

    const step = currentNumber === null ? null : steps.find((candidate) => candidate.number === currentNumber);
    if (step) {
      document.addEventListener("submit", () => sessionStorage.setItem("sw-fair-step", String(step.number)));
      renderPageContext(step);
    }
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", initialize);
  } else {
    initialize();
  }
})();
