document.addEventListener("DOMContentLoaded", () => {
  const form = document.getElementById("request-form");
  const modeInput = document.getElementById("request-mode");
  const modeButtons = document.querySelectorAll("[data-request-mode]");
  const singleFields = document.querySelectorAll(".single-request-field");
  const bulkFields = document.querySelectorAll(".bulk-request-field:not(#bulk-preview-panel)");
  const bulkFileInput = document.getElementById("bulk-file");
  const bulkFileName = document.getElementById("bulk-file-name");
  const bulkRowsInput = document.getElementById("bulk-rows-json");
  const bulkPreviewPanel = document.getElementById("bulk-preview-panel");
  const bulkPreviewHead = document.getElementById("bulk-preview-head");
  const bulkPreviewBody = document.getElementById("bulk-preview-body");
  const bulkPreviewSummary = document.getElementById("bulk-preview-summary");
  const bulkPreviewMessage = document.getElementById("bulk-preview-message");
  const companyCountInput = document.getElementById("company-count");
  let bulkRows = [];

  const escapeHtml = (value) =>
    String(value || "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#039;");

  const setPreviewMessage = (message, tone = "info") => {
    if (!bulkPreviewMessage) return;
    bulkPreviewMessage.textContent = message;
    bulkPreviewMessage.dataset.tone = tone;
    bulkPreviewMessage.hidden = !message;
  };

  const syncRowsInput = () => {
    if (bulkRowsInput) {
      bulkRowsInput.value = JSON.stringify(bulkRows);
    }
  };

  const renderPreviewRows = (rows, headers = [], truncated = false) => {
    bulkRows = rows.map((row) => ({
      ...row,
      priority: row.priority || "Medium",
    }));

    if (!bulkPreviewPanel || !bulkPreviewHead || !bulkPreviewBody || !bulkPreviewSummary) return;

    bulkPreviewPanel.hidden = false;
    bulkPreviewHead.innerHTML = `
      ${headers.map((header) => `<th>${escapeHtml(header)}</th>`).join("")}
      <th>Priority</th>
    `;
    bulkPreviewBody.innerHTML = bulkRows
      .map(
        (row, index) => `
          <tr>
            ${headers
              .map((header, headerIndex) => {
                const value = row.raw?.[header] || "";
                const rowMarker =
                  headerIndex === 0 ? `<span>Row ${escapeHtml(row.row_number)}</span>` : "";
                return `<td><strong>${escapeHtml(value || "-")}</strong>${rowMarker}</td>`;
              })
              .join("")}
            <td>
              <select class="priority-select" data-row-index="${index}">
                <option value="High"${row.priority === "High" ? " selected" : ""}>High</option>
                <option value="Medium"${row.priority === "Medium" ? " selected" : ""}>Medium</option>
                <option value="Low"${row.priority === "Low" ? " selected" : ""}>Low</option>
              </select>
            </td>
          </tr>
        `
      )
      .join("");

    bulkPreviewSummary.textContent = `${bulkRows.length} companies loaded. Set priority before submitting.`;
    setPreviewMessage(
      truncated ? "Only the first 250 company rows are shown for this preview." : "",
      "info"
    );
    syncRowsInput();
  };

  const clearPreviewRows = () => {
    bulkRows = [];
    syncRowsInput();
    if (bulkPreviewHead) bulkPreviewHead.innerHTML = "";
    if (bulkPreviewBody) bulkPreviewBody.innerHTML = "";
    if (bulkPreviewPanel) bulkPreviewPanel.hidden = true;
    setPreviewMessage("");
  };

  const previewBulkFile = async () => {
    const file = bulkFileInput?.files?.[0];
    if (!file) {
      clearPreviewRows();
      return;
    }

    if (!file.name.toLowerCase().endsWith(".xlsx")) {
      clearPreviewRows();
      if (bulkPreviewPanel) bulkPreviewPanel.hidden = false;
      setPreviewMessage("Upload only .xlsx Excel files.", "error");
      return;
    }

    if (bulkPreviewPanel) bulkPreviewPanel.hidden = false;
    if (bulkPreviewBody) bulkPreviewBody.innerHTML = "";
    setPreviewMessage("Reading Excel rows...", "info");

    const payload = new FormData();
    payload.append("bulk_file", file);

    try {
      const response = await fetch("/bulk-preview", {
        method: "POST",
        headers: {
          'X-CSRF-Token': window.csrfToken || ""
        },
        body: payload,
      });
      const result = await response.json();

      if (!response.ok || !result.ok) {
        clearPreviewRows();
        if (bulkPreviewPanel) bulkPreviewPanel.hidden = false;
        setPreviewMessage(result.error || "Could not read this Excel file.", "error");
        return;
      }

      renderPreviewRows(result.rows || [], result.headers || [], result.truncated);
      if (companyCountInput && result.rows?.length) {
        companyCountInput.value = String(result.rows.length);
      }
    } catch (error) {
      clearPreviewRows();
      if (bulkPreviewPanel) bulkPreviewPanel.hidden = false;
      setPreviewMessage("Could not preview this file. Please try again.", "error");
    }
  };

  const setMode = (mode) => {
    const isBulk = mode === "bulk";
    modeInput.value = mode;

    modeButtons.forEach((button) => {
      button.classList.toggle("active", button.dataset.requestMode === mode);
    });

    singleFields.forEach((field) => {
      field.hidden = isBulk;
      // Hidden fields must not block a bulk submission, so only the fields
      // visible for the current mode are marked as browser-required.
      field.querySelectorAll("[data-req]").forEach((input) => {
        input.required = !isBulk;
      });
    });

    bulkFields.forEach((field) => {
      field.hidden = !isBulk;
    });

    if (companyCountInput) {
      companyCountInput.required = isBulk;
    }

    if (bulkFileInput) {
      bulkFileInput.required = isBulk;
    }

    if (!isBulk) {
      clearPreviewRows();
    }
  };

  modeButtons.forEach((button) => {
    button.addEventListener("click", () => setMode(button.dataset.requestMode));
  });

  if (bulkFileInput && bulkFileName) {
    bulkFileInput.addEventListener("change", async () => {
      bulkFileName.textContent = bulkFileInput.files?.[0]?.name || "Upload Excel file";
      await previewBulkFile();
    });
  }

  if (bulkPreviewBody) {
    bulkPreviewBody.addEventListener("change", (event) => {
      if (!event.target.matches(".priority-select")) return;

      const rowIndex = Number(event.target.dataset.rowIndex);
      if (bulkRows[rowIndex]) {
        bulkRows[rowIndex].priority = event.target.value;
        syncRowsInput();
      }
    });
  }

  if (form) {
    form.addEventListener("submit", (event) => {

      if (modeInput.value === "bulk") {
        if (!bulkRows.length) {
          event.preventDefault();
          if (bulkPreviewPanel) bulkPreviewPanel.hidden = false;
          setPreviewMessage("Upload a valid Excel file and review the company priorities first.", "error");
        }
      }
    });
  }

  setMode(modeInput?.value || "single");

  // ── City dropdown, scoped to the selected state ─────
  // A plain native <select>, same widget as the State field, populated with
  // that state's cities — no separate text input/list combo (which browsers
  // could autofill/repaint with a dark background) needed.
  (() => {
    const stateSelect = document.getElementById("company-state");
    const citySelect = document.getElementById("company-city");
    if (!stateSelect || !citySelect) return;

    // Shared dataset (india-state-cities.js) — one source of truth reused by
    // every city dropdown across the app.
    const STATE_CITY_MAP = window.INDIA_STATE_CITIES || {};

    // Normalize a state name so map lookups survive stray whitespace/casing.
    const normalize = (value) => String(value || "").trim().toLowerCase();

    // Build a lookup keyed by the normalized state name so we don't care
    // about the exact casing/whitespace of either the map or the <select>.
    const NORMALIZED_STATE_CITY_MAP = Object.keys(STATE_CITY_MAP).reduce((acc, state) => {
      acc[normalize(state)] = STATE_CITY_MAP[state];
      return acc;
    }, {});

    const citiesForSelectedState = () =>
      NORMALIZED_STATE_CITY_MAP[normalize(stateSelect.value)] || [];

    stateSelect.addEventListener("change", () => {
      const cities = citiesForSelectedState();
      citySelect.innerHTML = "";

      const placeholder = document.createElement("option");
      placeholder.value = "";
      placeholder.disabled = true;
      placeholder.selected = true;

      if (cities.length) {
        placeholder.textContent = "Select city";
        citySelect.appendChild(placeholder);
        cities.forEach((city) => {
          const option = document.createElement("option");
          option.value = city;
          option.textContent = city;
          citySelect.appendChild(option);
        });
        citySelect.disabled = false;
      } else {
        placeholder.textContent = stateSelect.value ? "No cities available" : "Select a state first";
        citySelect.appendChild(placeholder);
        citySelect.disabled = true;
      }

      citySelect.dispatchEvent(new Event("change"));
    });
  })();

  // RECEIVABLES RECOVERY CYCLE INTERACTIVITY (SIDEBAR WIDGET)
  const cycleNodes = document.querySelectorAll(".cycle-node");
  const cycleLabels = document.querySelectorAll(".cycle-label");
  const nodeConnectors = document.querySelectorAll(".node-connector");
  const stepsOrder = ["prevent", "recover", "execute", "diagnose", "analyze", "strategize"];

  let currentStepIndex = 0;
  let cycleInterval = null;
  let isHovered = false;

  const cycleDesc = document.getElementById("cycle-step-desc");
  const stepsData = {
    prevent: "Implement policies to eliminate future exposure.",
    recover: "Unlock cash flow and resolve disputes.",
    execute: "Deploy targeted, non-aggressive interventions.",
    diagnose: "Identify root causes of blocked capital.",
    analyze: "Assess risk exposure and compliance gaps.",
    strategize: "Formulate a CFO-level recovery and defense plan."
  };

  const highlightStep = (stepName) => {
    // Clear active states
    cycleNodes.forEach(n => n.classList.remove("active"));
    cycleLabels.forEach(l => l.classList.remove("active"));
    nodeConnectors.forEach(c => c.classList.remove("active"));
    
    // Set active states on current elements
    const node = document.querySelector(`.cycle-node[data-step="${stepName}"]`);
    const label = document.querySelector(`.cycle-label.label-${stepName}`);
    const connector = document.querySelector(`.node-connector.line-${stepName}`);
    
    if (node) node.classList.add("active");
    if (label) label.classList.add("active");
    if (connector) connector.classList.add("active");

    // Update description banner smoothly
    if (cycleDesc) {
      cycleDesc.style.opacity = "0";
      cycleDesc.style.transform = "translateY(2px)";
      setTimeout(() => {
        cycleDesc.textContent = stepsData[stepName] || "";
        cycleDesc.className = "cycle-step-description";
        cycleDesc.classList.add(`theme-${stepName}`);
        cycleDesc.style.opacity = "1";
        cycleDesc.style.transform = "translateY(0)";
      }, 150);
    }
  };

  const startAutoCycle = () => {
    if (cycleInterval) clearInterval(cycleInterval);
    cycleInterval = setInterval(() => {
      if (!isHovered) {
        const stepName = stepsOrder[currentStepIndex];
        highlightStep(stepName);
        currentStepIndex = (currentStepIndex + 1) % stepsOrder.length;
      }
    }, 2500);
  };

  const stopAutoCycle = () => {
    if (cycleInterval) {
      clearInterval(cycleInterval);
      cycleInterval = null;
    }
  };

  // Bind SVG Node Hover Events
  cycleNodes.forEach(node => {
    const step = node.dataset.step;
    node.addEventListener("mouseenter", () => {
      isHovered = true;
      stopAutoCycle();
      highlightStep(step);
      currentStepIndex = (stepsOrder.indexOf(step) + 1) % stepsOrder.length;
    });

    node.addEventListener("mouseleave", () => {
      isHovered = false;
      startAutoCycle();
    });
  });

  // Start the cycle on load
  startAutoCycle();
});
