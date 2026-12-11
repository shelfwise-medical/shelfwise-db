(() => {
  function initializeDashboard() {
    const dateInput = document.getElementById("sw-as-of-date");
    const dashboard = document.querySelector(".shelfwise-dashboard");
    if (!dashboard || !dateInput) return;

    const refreshButton = document.getElementById("sw-refresh");
    const exportLink = document.getElementById("sw-export");
    const status = document.getElementById("sw-status");
    const errorMessage = document.getElementById("sw-error");
    const roomSelect = document.getElementById("sw-room-select");
    const productSelect = document.getElementById("sw-product-select");
    const fromInput = document.getElementById("sw-from-ts");
    const toInput = document.getElementById("sw-to-ts");
    const incidentRefreshButton = document.getElementById("sw-incident-refresh");
    const incidentStatus = document.getElementById("sw-incident-status");
    const incidentErrorMessage = document.getElementById("sw-incident-error");
    const numberFormat = new Intl.NumberFormat("en-US");
    const databasePath = window.location.pathname.replace(/\/+$/, "");
    let incidentRequest = 0;
    let shortageRequest = 0;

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

    function mapNamedQueryRows(payload, queryName, requiredColumns) {
      if (payload.error) {
        throw new Error(typeof payload.error === "string" ? payload.error : payload.error.message);
      }
      if (payload.truncated) {
        throw new Error(`The ${queryName} result was truncated.`);
      }
      if (!Array.isArray(payload.columns) || !Array.isArray(payload.rows)) {
        throw new Error(`The ${queryName} query returned an unexpected response.`);
      }

      const indexes = Object.fromEntries(payload.columns.map((name, index) => [name, index]));
      for (const column of requiredColumns) {
        if (indexes[column] === undefined) {
          throw new Error(`The ${queryName} query is missing the ${column} column.`);
        }
      }
      return payload.rows.map((values) =>
        Object.fromEntries(requiredColumns.map((column) => [column, values[indexes[column]]]))
      );
    }

    async function fetchJson(url, label) {
      const response = await fetch(url, { headers: { Accept: "application/json" } });
      if (!response.ok) {
        throw new Error(`${label} returned HTTP ${response.status}.`);
      }
      const payload = await response.json();
      if (payload.error) {
        throw new Error(typeof payload.error === "string" ? payload.error : payload.error.message);
      }
      return payload;
    }

    function objectRows(payload, tableName) {
      const rows = Array.isArray(payload) ? payload : payload.rows;
      if (!Array.isArray(rows) || rows.some((row) => row === null || typeof row !== "object" || Array.isArray(row))) {
        throw new Error(`The ${tableName} table returned an unexpected response.`);
      }
      return rows;
    }

    async function loadIncidentOptions() {
      const [locationPayload, productPayload] = await Promise.all([
        fetchJson(`${databasePath}/location.json?_shape=objects`, "Cold-room locations"),
        fetchJson(`${databasePath}/product.json?_shape=objects`, "Cold-chain products"),
      ]);
      const locations = objectRows(locationPayload, "location")
        .filter((row) => Number(row.is_cold_room) === 1)
        .sort((a, b) => Number(a.location_id) - Number(b.location_id));
      const products = objectRows(productPayload, "product")
        .filter((row) => Number(row.cold_chain) === 1)
        .sort((a, b) => Number(a.product_id) - Number(b.product_id));

      if (locations.length === 0) {
        throw new Error("No cold-room locations are available.");
      }
      if (products.length === 0) {
        throw new Error("No cold-chain products are available.");
      }

      roomSelect.replaceChildren();
      for (const location of locations) {
        const option = element("option", "", location.name);
        option.value = location.location_id;
        roomSelect.append(option);
      }

      productSelect.replaceChildren();
      for (const product of products) {
        const limits = `${product.min_temp_c} to ${product.max_temp_c} °C`;
        const option = element("option", "", `${product.name} (${limits})`);
        option.value = product.product_id;
        option.dataset.minTemp = product.min_temp_c;
        option.dataset.maxTemp = product.max_temp_c;
        productSelect.append(option);
      }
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
        if (row.safe_available_qty < 0) {
          productCell.append(
            document.createElement("br"),
            element("span", "sw-negative-stock-badge", "Negative safe stock")
          );
        }
        tr.append(productCell);

        const values = [
          row.eligible_stock_qty,
          row.allocated_qty,
          row.safe_available_qty,
          row.outstanding_demand_qty,
          row.shortage_qty,
        ];
        for (const [index, value] of values.entries()) {
          let className = index === values.length - 1 ? "sw-number sw-shortage-cell" : "sw-number";
          if (index === 2 && value < 0) {
            className += " sw-safe-stock-negative";
          }
          tr.append(element("td", className, formatNumber(value)));
        }
        tbody.append(tr);
      }
    }

    function renderIncidentMetrics(readings, holds) {
      const outsideCount = readings.filter((row) => row.temperature_status !== "Within limits").length;
      const peakTemperature = readings.length
        ? Math.max(...readings.map((row) => row.temp_c))
        : null;
      const openHolds = holds.filter((row) => row.hold_status === "Open");
      const blockedUnits = openHolds.reduce((total, row) => total + row.current_qty, 0);
      const metricValues = [
        ["sw-out-of-range-count", outsideCount],
        ["sw-peak-temperature", peakTemperature === null ? "—" : `${peakTemperature.toFixed(1)} °C`],
        ["sw-hold-count", holds.length],
        ["sw-blocked-units", formatNumber(blockedUnits)],
      ];
      for (const [id, value] of metricValues) {
        document.getElementById(id).textContent = typeof value === "number" ? formatNumber(value) : value;
      }

      document.getElementById("sw-metric-out-of-range").classList.toggle("is-alert", outsideCount > 0);
      document.getElementById("sw-metric-holds").classList.toggle("is-alert", holds.length > 0);
      document.getElementById("sw-metric-blocked").classList.toggle("is-alert", blockedUnits > 0);

      const selectedProduct = productSelect.selectedOptions[0];
      const band = selectedProduct
        ? `${selectedProduct.textContent.split(" (")[0]}: ${selectedProduct.dataset.minTemp} to ${selectedProduct.dataset.maxTemp} °C`
        : "Selected product limits";
      document.getElementById("sw-temperature-band").textContent = band;
      return { outsideCount, blockedUnits };
    }

    function renderSensorTimeline(readings) {
      const container = document.getElementById("sw-sensor-timeline");
      container.replaceChildren();
      if (readings.length === 0) {
        container.append(element("p", "sw-chart-empty", "No sensor readings in this room and time window."));
        return;
      }

      let minimum = Infinity;
      let maximum = -Infinity;
      for (const row of readings) {
        minimum = Math.min(minimum, row.temp_c, row.min_temp_c);
        maximum = Math.max(maximum, row.temp_c, row.max_temp_c);
      }
      minimum -= 2;
      maximum += 2;
      const temperatureRange = Math.max(1, maximum - minimum);
      const bandBottom = ((readings[0].min_temp_c - minimum) / temperatureRange) * 100;
      const bandHeight = ((readings[0].max_temp_c - readings[0].min_temp_c) / temperatureRange) * 100;

      for (const row of readings) {
        const withinLimits = row.temperature_status === "Within limits";
        const item = element("div", `sw-reading ${withinLimits ? "is-within" : "is-outside"}`);
        item.setAttribute("role", "listitem");
        item.setAttribute(
          "aria-label",
          `${row.ts.replace("T", " ")}: ${row.temp_c.toFixed(1)} degrees Celsius, ${row.temperature_status.toLowerCase()}`
        );
        item.title = `${row.ts.replace("T", " ")} · ${row.temp_c.toFixed(1)} °C · ${row.temperature_status}`;

        const value = element("span", "sw-reading-value", `${row.temp_c.toFixed(1)}°`);
        const plot = element("span", "sw-reading-plot");
        plot.style.setProperty("--sw-band-bottom", `${bandBottom}%`);
        plot.style.setProperty("--sw-band-height", `${bandHeight}%`);
        const bar = element("span", "sw-reading-bar");
        const height = ((row.temp_c - minimum) / temperatureRange) * 112;
        bar.style.height = `${Math.max(3, height)}px`;
        plot.append(bar);

        const time = element("span", "sw-reading-time", row.ts.slice(11, 16));
        item.append(value, plot, time);
        container.append(item);
      }
    }

    function renderAffectedBatches(holds) {
      const tbody = document.getElementById("sw-affected-rows");
      tbody.replaceChildren();
      if (holds.length === 0) {
        const tr = element("tr");
        const td = element("td", "sw-chart-empty", "No batch holds overlap this room and time window.");
        td.colSpan = 5;
        tr.append(td);
        tbody.append(tr);
        return;
      }

      for (const hold of holds) {
        const tr = element("tr", hold.hold_status === "Open" ? "sw-hold-active" : "");
        const productCell = element("td", "sw-product-cell");
        productCell.append(element("span", "sw-affected-product", hold.product_name));
        const lotLink = element("a", "sw-product-link", hold.lot_no);
        lotLink.href = `${databasePath}/batch/${encodeURIComponent(hold.batch_id)}`;
        productCell.append(document.createElement("br"), lotLink);

        const startedAt = element("td", "", hold.from_ts.replace("T", " "));
        const statusCell = element("td", "sw-hold-reason");
        statusCell.append(element("strong", "", hold.hold_status), element("span", "", hold.reason));
        const quantity = element("td", "sw-number", formatNumber(hold.current_qty));
        const expiry = element("td", "", hold.expiry_date);
        tr.append(productCell, startedAt, statusCell, quantity, expiry);
        tbody.append(tr);
      }
    }

    function showShortageError(error) {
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
      status.textContent = "Shortage data could not be refreshed.";
      status.dataset.state = "error";
    }

    function showIncidentError(error) {
      for (const id of [
        "sw-out-of-range-count",
        "sw-peak-temperature",
        "sw-hold-count",
        "sw-blocked-units",
      ]) {
        document.getElementById(id).textContent = "-";
      }
      for (const id of [
        "sw-metric-out-of-range",
        "sw-metric-holds",
        "sw-metric-blocked",
      ]) {
        document.getElementById(id).classList.remove("is-alert");
      }
      document.getElementById("sw-sensor-timeline").replaceChildren();
      document.getElementById("sw-affected-rows").replaceChildren();
      incidentErrorMessage.textContent = `Unable to load cold-chain data: ${error.message}`;
      incidentErrorMessage.hidden = false;
      incidentStatus.textContent = "Cold-chain data could not be refreshed.";
      incidentStatus.dataset.state = "error";
    }

    async function refresh() {
      const request = ++shortageRequest;
      const asOfDate = dateInput.value;

      if (!asOfDate) {
        showShortageError(new Error("Choose a valid reference date."));
        refreshButton.disabled = false;
        return;
      }

      updateExportLink();
      errorMessage.hidden = true;
      status.textContent = "Updating shortage data...";
      status.dataset.state = "loading";
      refreshButton.disabled = true;
      try {
        const queryUrl = `${databasePath}/shortage_list.json?as_of_date=${encodeURIComponent(asOfDate)}`;
        const payload = await fetchJson(queryUrl, "Shortage query");
        if (request !== shortageRequest) return;

        const rows = mapRows(payload);

        renderMetrics(rows);
        renderShortageChart(rows);
        renderSupplyChart(rows);
        renderActionTable(rows);
        status.textContent = rows.length
          ? `${formatNumber(rows.length)} products in shortage as of ${asOfDate}.`
          : `No products in shortage as of ${asOfDate}.`;
        status.dataset.state = "ready";
      } catch (error) {
        if (request === shortageRequest) {
          showShortageError(error);
        }
      } finally {
        if (request === shortageRequest) {
          refreshButton.disabled = false;
        }
      }
    }

    async function refreshIncident() {
      const request = ++incidentRequest;
      const locationId = roomSelect.value;
      const productId = productSelect.value;
      const fromTs = fromInput.value.length === 16 ? `${fromInput.value}:00` : fromInput.value;
      const toTs = toInput.value.length === 16 ? `${toInput.value}:59` : toInput.value;
      if (!locationId || !productId || !fromTs || !toTs || fromTs > toTs) {
        showIncidentError(new Error("Choose a cold room, product and valid time window."));
        incidentRefreshButton.disabled = false;
        return;
      }

      incidentErrorMessage.hidden = true;
      incidentStatus.textContent = "Updating cold-chain data...";
      incidentStatus.dataset.state = "loading";
      incidentRefreshButton.disabled = true;
      try {
        const params = new URLSearchParams({
          location_id: locationId,
          product_id: productId,
          from_ts: fromTs,
          to_ts: toTs,
        });
        const holdsParams = new URLSearchParams({
          location_id: locationId,
          from_ts: fromTs,
          to_ts: toTs,
        });
        const [readingPayload, holdPayload] = await Promise.all([
          fetchJson(`${databasePath}/cold_room_temperature_log.json?${params}`, "Temperature timeline query"),
          fetchJson(`${databasePath}/cold_room_affected_batches.json?${holdsParams}`, "Affected batches query"),
        ]);
        if (request !== incidentRequest) return;

        const readings = mapNamedQueryRows(readingPayload, "Temperature timeline", [
          "ts",
          "temp_c",
          "min_temp_c",
          "max_temp_c",
          "temperature_status",
        ]).map((row) => {
          for (const column of ["temp_c", "min_temp_c", "max_temp_c"]) {
            row[column] = Number(row[column]);
            if (!Number.isFinite(row[column])) {
              throw new Error(`The temperature timeline returned an invalid ${column} value.`);
            }
          }
          return row;
        });
        const holds = mapNamedQueryRows(holdPayload, "Affected batches", [
          "hold_id",
          "batch_id",
          "lot_no",
          "product_name",
          "expiry_date",
          "from_ts",
          "to_ts",
          "hold_status",
          "reason",
          "current_qty",
        ]).map((row) => {
          row.current_qty = Number(row.current_qty);
          if (!Number.isFinite(row.current_qty)) {
            throw new Error("The affected-batches query returned an invalid current_qty value.");
          }
          return row;
        });

        const { outsideCount, blockedUnits } = renderIncidentMetrics(readings, holds);
        renderSensorTimeline(readings);
        renderAffectedBatches(holds);
        const roomName = roomSelect.selectedOptions[0].textContent;
        incidentStatus.textContent =
          `${formatNumber(readings.length)} readings; ${formatNumber(outsideCount)} outside limits. ` +
          `${formatNumber(holds.length)} affected batch holds; ${formatNumber(blockedUnits)} units in open holds for ${roomName}.`;
        incidentStatus.dataset.state = "ready";
      } catch (error) {
        if (request === incidentRequest) showIncidentError(error);
      } finally {
        if (request === incidentRequest) incidentRefreshButton.disabled = false;
      }
    }

    refreshButton.addEventListener("click", refresh);
    dateInput.addEventListener("change", refresh);
    incidentRefreshButton.addEventListener("click", refreshIncident);
    for (const control of [roomSelect, productSelect, fromInput, toInput]) {
      control.addEventListener("change", refreshIncident);
    }
    updateExportLink();
    refresh();

    loadIncidentOptions()
      .then(refreshIncident)
      .catch(showIncidentError);
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", initializeDashboard);
  } else {
    initializeDashboard();
  }
})();
