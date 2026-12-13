(() => {
  function initializeDashboard() {
    const dateInput = document.getElementById("sw-as-of-date");
    const dashboard = document.querySelector(".shelfwise-dashboard");
    if (!dashboard || !dateInput) return;

    const refreshButton = document.getElementById("sw-refresh");
    const exportLink = document.getElementById("sw-export");
    const status = document.getElementById("sw-status");
    const errorMessage = document.getElementById("sw-error");
    const numberFormat = new Intl.NumberFormat("en-US");
    const databasePath = window.location.pathname.replace(/\/+$/, "");

    function formatNumber(value) {
      return numberFormat.format(value);
    }

    function element(tagName, className, text) {
      const node = document.createElement(tagName);
      if (className) node.className = className;
      if (text !== undefined) node.textContent = text;
      return node;
    }

    function updateExportLink() {
      const date = encodeURIComponent(dateInput.value);
      exportLink.href = `${databasePath}/shortage_list.csv?as_of_date=${date}`;
    }

    function mapRows(payload) {
      if (payload.error) {
        throw new Error(typeof payload.error === "string" ? payload.error : payload.error.message);
      }
      if (payload.truncated) {
        throw new Error("The shortage result was truncated; export and dashboard totals may be incomplete.");
      }
      if (!Array.isArray(payload.columns) || !Array.isArray(payload.rows)) {
        throw new Error("The shortage query returned an unexpected response.");
      }

      const indexes = Object.fromEntries(payload.columns.map((name, index) => [name, index]));
      const requiredColumns = [
        "product_id",
        "product_name",
        "cold_chain",
        "eligible_stock_qty",
        "allocated_qty",
        "safe_available_qty",
        "outstanding_demand_qty",
        "shortage_qty",
      ];
      for (const column of requiredColumns) {
        if (indexes[column] === undefined) {
          throw new Error(`The shortage query is missing the ${column} column.`);
        }
      }

      return payload.rows.map((values) => {
        const row = {};
        for (const column of requiredColumns) {
          row[column] = values[indexes[column]];
        }
        for (const column of requiredColumns.slice(2)) {
          row[column] = Number(row[column]);
          if (!Number.isFinite(row[column])) {
            throw new Error(`The shortage query returned an invalid ${column} value.`);
          }
        }
        return row;
      });
    }

    function renderMetrics(rows) {
      const totalDeficit = rows.reduce((total, row) => total + row.shortage_qty, 0);
      const coldChainCount = rows.filter((row) => row.cold_chain === 1).length;
      const metrics = [
        ["sw-shortage-count", "sw-metric-count", rows.length],
        ["sw-deficit-total", "sw-metric-deficit", totalDeficit],
        ["sw-cold-chain-count", "sw-metric-cold-chain", coldChainCount],
      ];

      for (const [valueId, cardId, value] of metrics) {
        document.getElementById(valueId).textContent = formatNumber(value);
        document.getElementById(cardId).classList.toggle("is-alert", value > 0);
      }
    }

    function renderShortageChart(rows) {
      const container = document.getElementById("sw-shortage-chart");
      container.replaceChildren();
      if (rows.length === 0) {
        container.append(element("p", "sw-chart-empty", "No products are in shortage for this date."));
        return;
      }

      const topRows = [...rows].sort((a, b) => b.shortage_qty - a.shortage_qty).slice(0, 8);
      const maxShortage = Math.max(...topRows.map((row) => row.shortage_qty));
      for (const row of topRows) {
        const item = element("div", "sw-bar-row");
        item.append(element("span", "sw-chart-product", row.product_name));

        const track = element("div", "sw-bar-track");
        track.setAttribute("role", "img");
        track.setAttribute(
          "aria-label",
          `${row.product_name}: shortage ${formatNumber(row.shortage_qty)} units`
        );
        const bar = element("span", `sw-bar-fill ${row.cold_chain === 1 ? "sw-cold" : "sw-ambient"}`);
        bar.style.width = `${(row.shortage_qty / maxShortage) * 100}%`;
        track.append(bar);
        item.append(track, element("span", "sw-chart-value", formatNumber(row.shortage_qty)));
        container.append(item);
      }
    }

    function renderSupplyChart(rows) {
      const container = document.getElementById("sw-supply-chart");
      container.replaceChildren();
      if (rows.length === 0) {
        container.append(element("p", "sw-chart-empty", "No shortage comparisons for this date."));
        return;
      }

      const topRows = [...rows].sort((a, b) => b.shortage_qty - a.shortage_qty).slice(0, 8);
      const maxTotal = Math.max(
        ...topRows.map((row) => Math.max(0, row.safe_available_qty) + row.shortage_qty)
      );
      for (const row of topRows) {
        const item = element("div", "sw-stack-row");
        item.append(element("span", "sw-chart-product", row.product_name));

        const safe = Math.max(0, row.safe_available_qty);
        const track = element("div", "sw-stack-track");
        track.setAttribute("role", "img");
        track.setAttribute(
          "aria-label",
          `${row.product_name}: ${formatNumber(safe)} safe available and ${formatNumber(row.shortage_qty)} shortage`
        );
        const safeBar = element("span", "sw-stack-safe");
        safeBar.style.width = `${(safe / maxTotal) * 100}%`;
        const deficitBar = element("span", "sw-stack-deficit");
        deficitBar.style.width = `${(row.shortage_qty / maxTotal) * 100}%`;
        track.append(safeBar, deficitBar);
        item.append(track);
        item.append(
          element(
            "span",
            "sw-stack-label",
            `${formatNumber(row.safe_available_qty)} safe / ${formatNumber(row.shortage_qty)} short`
          )
        );
        container.append(item);
      }
    }

    function renderActionTable(rows) {
      const tbody = document.getElementById("sw-action-rows");
      tbody.replaceChildren();
      if (rows.length === 0) {
        const tr = element("tr");
        const td = element("td", "sw-chart-empty", "No product shortages for this reference date.");
        td.colSpan = 6;
        tr.append(td);
        tbody.append(tr);
        return;
      }

      for (const row of rows) {
        const tr = element("tr");
        const productCell = element("td", "sw-product-cell");
        const productLink = element("a", "sw-product-link", row.product_name);
        productLink.href = `${databasePath}/product/${encodeURIComponent(row.product_id)}`;
        productCell.append(productLink);

        const badge = element(
          "span",
          row.cold_chain === 1 ? "sw-cold-badge" : "sw-ambient-badge",
          row.cold_chain === 1 ? "Cold-chain" : "Ambient"
        );
        badge.setAttribute("aria-label", row.cold_chain === 1 ? "Cold-chain product" : "Ambient product");
        productCell.append(document.createElement("br"), badge);
        tr.append(productCell);

        const values = [
          row.eligible_stock_qty,
          row.allocated_qty,
          row.safe_available_qty,
          row.outstanding_demand_qty,
          row.shortage_qty,
        ];
        for (const [index, value] of values.entries()) {
          const className = index === values.length - 1 ? "sw-number sw-shortage-cell" : "sw-number";
          tr.append(element("td", className, formatNumber(value)));
        }
        tbody.append(tr);
      }
    }

    function showError(error) {
      for (const id of ["sw-shortage-count", "sw-deficit-total", "sw-cold-chain-count"]) {
        document.getElementById(id).textContent = "-";
      }
      for (const id of ["sw-metric-count", "sw-metric-deficit", "sw-metric-cold-chain"]) {
        document.getElementById(id).classList.remove("is-alert");
      }
      for (const id of ["sw-shortage-chart", "sw-supply-chart", "sw-action-rows"]) {
        document.getElementById(id).replaceChildren();
      }
      errorMessage.textContent = `Unable to load shortage dashboard: ${error.message}`;
      errorMessage.hidden = false;
      status.textContent = "Dashboard data could not be refreshed.";
      status.dataset.state = "error";
    }

    async function refresh() {
      if (!dateInput.value) {
        showError(new Error("Choose a valid reference date."));
        return;
      }

      updateExportLink();
      errorMessage.hidden = true;
      status.textContent = "Updating shortage data...";
      status.dataset.state = "loading";
      refreshButton.disabled = true;
      try {
        const queryUrl = `${databasePath}/shortage_list.json?as_of_date=${encodeURIComponent(dateInput.value)}`;
        const response = await fetch(queryUrl, { headers: { Accept: "application/json" } });
        if (!response.ok) {
          throw new Error(`Shortage query returned HTTP ${response.status}.`);
        }
        const payload = await response.json();
        const rows = mapRows(payload);

        renderMetrics(rows);
        renderShortageChart(rows);
        renderSupplyChart(rows);
        renderActionTable(rows);
        status.textContent = rows.length
          ? `${formatNumber(rows.length)} products in shortage as of ${dateInput.value}.`
          : `No products in shortage as of ${dateInput.value}.`;
        status.dataset.state = "ready";
      } catch (error) {
        showError(error);
      } finally {
        refreshButton.disabled = false;
      }
    }

    refreshButton.addEventListener("click", refresh);
    dateInput.addEventListener("change", refresh);
    updateExportLink();
    refresh();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", initializeDashboard);
  } else {
    initializeDashboard();
  }
})();
