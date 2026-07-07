tailwind.config = {
  darkMode: "class",
  theme: {
    extend: {
      colors: {
        surface: "#f8f9fa",
        "surface-white": "#ffffff",
        primary: "#000000",
        secondary: "#5d5e61",
        divider: "#E0DFE3",
        "vibrant-red": "#FF3131",
        "on-surface": "#191c1d",
        "on-surface-variant": "#4c4546",
      },
      spacing: {
        "margin-desktop": "40px",
        "stack-lg": "24px",
      },
      fontFamily: {
        "body-md": ["Inter"],
        "headline-lg": ["Inter"],
      },
      fontSize: {
        "body-md": ["14px", { lineHeight: "20px", fontWeight: "400" }],
        "headline-lg": ["32px", { lineHeight: "40px", fontWeight: "600" }],
      },
    },
  },
};

document.addEventListener("DOMContentLoaded", () => {
  const searchInput = document.getElementById("request-table-search");
  const employeeSearchInput = document.getElementById("employee-status-search");
  const employeePendingCount = document.getElementById("employee-pending-count");
  const employeeAssignedCount = document.getElementById("employee-assigned-count");
  const employeeCompletedCount = document.getElementById("employee-completed-count");
  const employeeTaskResults = document.getElementById("employee-task-results");
  const employeePendingList = document.getElementById("employee-pending-list");
  const employeeAssignedList = document.getElementById("employee-assigned-list");
  const employeeCompletedList = document.getElementById("employee-completed-list");
  const tableBody = document.getElementById("request-table-body");
  const emptyRow = document.getElementById("empty-request-row");
  let requestPagination;
  const defaultItemsPerPage = 10;
  let activeFilter = "all";

  const statusTone = {
    Pending: "status-pending",
    Assigned: "status-assigned",
    "In Progress": "status-progress",
    "Report Generated": "status-generated",
    Delivered: "status-delivered",
  };

  function setStatusTone(select) {
    select.className = `status-select ${statusTone[select.value] || "status-pending"}`;
  }

  function showToast(message) {
    const toast = document.createElement("div");
    toast.className = "request-toast";
    toast.textContent = message;
    document.body.appendChild(toast);
    setTimeout(() => toast.remove(), 2200);
  }

  function debounce(func, wait) {
    let timeout;
    return function executedFunction(...args) {
      const later = () => {
        clearTimeout(timeout);
        func(...args);
      };
      clearTimeout(timeout);
      timeout = setTimeout(later, wait);
    };
  }

  function escapeHtml(value) {
    return String(value || "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#039;");
  }

  // Setup agency inputs to auto-save on blur
  function setupAgencyInputs(row) {
    const inputs = row.querySelectorAll(".agency-name-input, .agency-activity-input");
    inputs.forEach(input => {
      input.addEventListener("change", async () => {
        await syncStatus(row, "Agency updated");
      });
      input.addEventListener("keydown", async (e) => {
        if (e.key === "Enter") {
          input.blur(); // will trigger change if value changed
        }
      });
    });
  }

  async function syncStatus(row, successMessage) {
    const requestId = row.dataset.requestId;
    const statusSelect = row.querySelector(".status-select");
    const assignedInput = row.querySelector(".assigned-input");
    
    // Agency fields
    const agencyNameInput = row.querySelector(".agency-name-input");
    const agencyActivityInput = row.querySelector(".agency-activity-input");
    
    // Report file field
    const reportInput = row.querySelector(".admin-report-input");

    setStatusTone(statusSelect);

    const formData = new FormData();
    formData.append("request_id", requestId);
    formData.append("status", statusSelect.value);
    formData.append("assigned_to", assignedInput.value);
    
    if (agencyNameInput) formData.append("agency_name", agencyNameInput.value);
    if (agencyActivityInput) formData.append("agency_activity", agencyActivityInput.value);
    if (reportInput && reportInput.files && reportInput.files[0]) {
      formData.append("report_file", reportInput.files[0]);
    }

    const response = await fetch("/admin-request-status", {
      method: "POST",
      headers: {
        'X-CSRF-Token': window.csrfToken || ""
      },
      body: formData,
    });

    if (!response.ok) {
      showToast("Could not sync status. Try again.");
      return;
    }

    const result = await response.json();
    row.dataset.assignedTo = assignedInput.value.trim().toLowerCase();
    row.dataset.taskStatus = statusSelect.value;
    
    // If a file was uploaded, refresh the page to show the new download link or just update the link
    if (reportInput && reportInput.files && reportInput.files[0]) {
      showToast("Report updated successfully. Refreshing...");
      setTimeout(() => location.reload(), 1000);
      return;
    }
    
    // If assigned (not Unassigned), update the badge
    if (assignedInput.value !== "Unassigned") {
      const btn = row.querySelector(".assign-request-button");
      const badge = row.querySelector(".assigned-badge");
      if (btn) btn.style.display = "none";
      if (badge) badge.style.display = "flex";
      
      // Update original assignee to lock it in
      assignedInput.dataset.originalAssignee = assignedInput.value.trim();
    }
    
    const agencyName = agencyNameInput?.value || "";
    const agencyActivity = agencyActivityInput?.value || "";
    const clientName = row.querySelector(".client-cell")?.innerText || "";
    const targetName = row.querySelector(".target-cell")?.innerText || "";
    row.dataset.search = `${requestId} ${clientName} ${targetName} ${assignedInput.value} ${agencyName} ${agencyActivity}`;
    
    showToast(successMessage || `${requestId} updated for user tracking.`);
    applyOverdueLogic();
    updateEmployeeSummary();
    updateFilterCounts();
    filterRows();
    updateUnassignedBanner();
  }

  function applyOverdueLogic() {
    const now = new Date();
    tableBody.querySelectorAll("tr[data-request-id]").forEach((row) => {
      const dueToStr = row.dataset.dueTo;
      const status = row.dataset.taskStatus || "";
      const isCompleted = ["Delivered", "Completed", "Fulfilled", "Report Generated"].includes(status);
      
      if (dueToStr && !isCompleted) {
        const dueToDate = new Date(dueToStr);
        if (dueToDate < now) {
          row.classList.add("row-overdue");
        } else {
          row.classList.remove("row-overdue");
        }
      } else {
        row.classList.remove("row-overdue");
      }
    });
  }

  function sortRows() {
    const rows = Array.from(tableBody.querySelectorAll("tr[data-request-id]"));
    const now = new Date();
    
    const getSortValue = (row) => {
      const priority = (row.dataset.priority || "").trim().toLowerCase();
      const isHigh = priority === "high" ? 2 : 0;
      
      let isOverdue = 0;
      const status = row.dataset.taskStatus || "";
      const isCompleted = ["Delivered", "Completed", "Fulfilled", "Report Generated"].includes(status);
      const dueToStr = row.dataset.dueTo;
      
      if (dueToStr && !isCompleted) {
        const dueToDate = new Date(dueToStr);
        if (dueToDate && now > dueToDate) {
          isOverdue = 1;
        }
      }
      
      return isHigh || isOverdue;
    };

    rows.sort((a, b) => {
      const valA = getSortValue(a);
      const valB = getSortValue(b);
      if (valA !== valB) {
        return valB - valA;
      }
      const idA = a.dataset.requestId || "";
      const idB = b.dataset.requestId || "";
      return idB.localeCompare(idA, undefined, { numeric: true });
    });
    rows.forEach(row => tableBody.appendChild(row));
  }

  function updateUnassignedBanner() {
    const banner = document.getElementById("unassigned-banner");
    if (!banner) return;

    const unassignedRows = Array.from(tableBody.querySelectorAll('tr[data-request-id]')).filter(row => 
      (row.dataset.assignedTo || "unassigned") === "unassigned"
    );
    const count = unassignedRows.length;

    if (count === 0) {
      banner.style.display = "none";
    } else {
      banner.style.display = "flex";
      const countSpan = banner.querySelector(".banner-text span");
      if (countSpan) countSpan.textContent = String(count);
    }
  }

  function statusBucket(status, row) {
    const isDone = ["Delivered", "Completed", "Fulfilled", "Report Generated"].includes(status);
    if (isDone) return "completed";
    
    const assignee = row.dataset.assignedTo || "unassigned";
    if (assignee !== "unassigned") return "assigned";
    
    return "pending";
  }

  function getRowFilterCategory(row) {
    const assignee = (row.dataset.assignedTo || "unassigned").toLowerCase();
    const status = row.dataset.taskStatus || "Pending";
    const isDone = ["Delivered", "Completed", "Fulfilled", "Report Generated"].includes(status);
    if (isDone) return "completed";
    if (assignee === "unassigned") return "unassigned";
    return "assigned";
  }

  function updateFilterCounts() {
    const rows = Array.from(tableBody.querySelectorAll("tr[data-request-id]"));
    const counts = { all: rows.length, unassigned: 0, assigned: 0, pending: 0, completed: 0, "high-priority": 0 };

    rows.forEach(row => {
      const cat = getRowFilterCategory(row);
      if (cat === "unassigned") {
        counts.unassigned++;
        counts.pending++;
      } else if (cat === "assigned") {
        counts.assigned++;
      } else {
        counts.completed++;
      }
      if ((row.dataset.priority || "").toLowerCase() === "high") {
        counts["high-priority"]++;
      }
    });

    // Pending = unassigned + assigned (i.e. not yet completed)
    counts.pending = counts.unassigned + counts.assigned;

    const ids = ["all", "unassigned", "assigned", "pending", "completed", "high-priority"];
    ids.forEach(id => {
      const el = document.getElementById(`filter-count-${id}`);
      if (el) el.textContent = String(counts[id]);
    });
  }

  function taskSummaryFromRow(row) {
    return {
      requestId: row.dataset.requestId || "",
      client: row.querySelector(".client-cell")?.innerText.trim() || "-",
      target: row.querySelector(".target-cell")?.innerText.trim() || "-",
      assignee: row.querySelector(".assigned-input")?.value.trim() || "Unassigned",
      status: row.dataset.taskStatus || "Pending",
    };
  }

  function renderTaskList(container, tasks) {
    if (!container) return;

    if (!tasks.length) {
      container.innerHTML = '<p class="employee-task-empty">No tasks found.</p>';
      return;
    }

    container.innerHTML = tasks
      .map(
        (task) => `
          <article class="employee-task-result">
            <strong>${escapeHtml(task.requestId)}</strong>
            <span>${escapeHtml(task.target)}</span>
            <small>${escapeHtml(task.client)} &middot; ${escapeHtml(task.status)}</small>
          </article>
        `
      )
      .join("");
  }

  function updateEmployeeSummary() {
    const term = (employeeSearchInput?.value || "").trim().toLowerCase();
    const counts = { pending: 0, assigned: 0, completed: 0 };
    const tasks = { pending: [], assigned: [], completed: [] };

    tableBody.querySelectorAll("tr[data-request-id]").forEach((row) => {
      const rowAssignee = (row.dataset.assignedTo || "").toLowerCase();
      if (!term || !rowAssignee.includes(term)) return;
      
      const bucket = statusBucket(row.dataset.taskStatus, row);
      counts[bucket] += 1;
      tasks[bucket].push(taskSummaryFromRow(row));
    });

    if (employeePendingCount) employeePendingCount.textContent = String(counts.pending);
    if (employeeAssignedCount) employeeAssignedCount.textContent = String(counts.assigned);
    if (employeeCompletedCount) employeeCompletedCount.textContent = String(counts.completed);

    if (employeeTaskResults) {
      employeeTaskResults.classList.toggle("has-search", Boolean(term));
    }
    renderTaskList(employeePendingList, term ? tasks.pending : []);
    renderTaskList(employeeAssignedList, term ? tasks.assigned : []);
    renderTaskList(employeeCompletedList, term ? tasks.completed : []);
  }

  function filterRows() {
    const term = (searchInput?.value || "").trim().toLowerCase();
    const employeeTerm = (employeeSearchInput?.value || "").trim().toLowerCase();
    let visibleCount = 0;

    tableBody.querySelectorAll("tr[data-request-id]").forEach((row) => {
      const matchesRequest = !term || row.dataset.search.toLowerCase().includes(term);
      const rowAssignee = (row.dataset.assignedTo || "").toLowerCase();
      const matchesEmployee = !employeeTerm || rowAssignee.includes(employeeTerm);

      // Filter tab logic
      let matchesTab = true;
      if (activeFilter !== "all") {
        const cat = getRowFilterCategory(row);
        if (activeFilter === "unassigned") {
          matchesTab = cat === "unassigned";
        } else if (activeFilter === "assigned") {
          matchesTab = cat === "assigned";
        } else if (activeFilter === "pending") {
          matchesTab = cat === "unassigned" || cat === "assigned";
        } else if (activeFilter === "completed") {
          matchesTab = cat === "completed";
        } else if (activeFilter === "high-priority") {
          matchesTab = (row.dataset.priority || "").toLowerCase() === "high";
        }
      }
      
      const matches = matchesRequest && matchesEmployee && matchesTab;
      row.classList.toggle("hidden", !matches);
      if (matches) visibleCount++;
    });

    if (emptyRow) emptyRow.classList.toggle("hidden", visibleCount !== 0);
    
    if (requestPagination) {
      requestPagination.itemsPerPage = defaultItemsPerPage;
      requestPagination.update();
    }
  }

    // Event Listeners
    document.querySelectorAll(".assigned-input").forEach((select) => {
      // Make sure we have initial state
      if (!select.dataset.originalAssignee) {
        select.dataset.originalAssignee = select.value.trim();
      }
      
      select.addEventListener("change", (e) => {
        e.stopPropagation(); // prevent any bubble up that might trigger save
        const row = select.closest("tr");
        const original = select.dataset.originalAssignee || "Unassigned";
        const current = select.value.trim();
        const assignBtn = row.querySelector(".assign-request-button");
        const assignedBadge = row.querySelector(".assigned-badge");
        
        if (current !== original) {
          if (assignBtn) assignBtn.style.display = "inline-flex";
          if (assignedBadge) assignedBadge.style.display = "none";
        } else {
          if (original === "Unassigned") {
            if (assignBtn) assignBtn.style.display = "inline-flex";
            if (assignedBadge) assignedBadge.style.display = "none";
          } else {
            if (assignBtn) assignBtn.style.display = "none";
            if (assignedBadge) assignedBadge.style.display = "flex";
          }
        }
      });
    });
  
    document.querySelectorAll(".assign-request-button").forEach((button) => {
      button.addEventListener("click", () => {
        const row = button.closest("tr");
        const assignedInput = row.querySelector(".assigned-input");
        if (assignedInput.value === "Unassigned") {
          showToast("Please select an analyst first.");
          return;
        }
        
        // This will trigger the actual save via fetch in syncStatus
        syncStatus(row);
      });
    });

  document.querySelectorAll(".deliver-suggested-btn").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const reqId = btn.dataset.reqId;
      const reportFile = btn.dataset.reportFile;
      const report = btn.dataset.report;
      const reportUrl = btn.dataset.reportUrl;
      
      const payload = {
        request_id: reqId,
        status: "Delivered",
        copy_report_from: {
          report_file: reportFile,
          report: report,
          report_url: reportUrl
        }
      };

      const response = await fetch("/admin-request-status", {
        method: "POST",
        headers: { 
          "Content-Type": "application/json",
          "X-CSRF-Token": window.csrfToken || ""
        },
        body: JSON.stringify(payload)
      });

      if (!response.ok) {
        showToast("Could not deliver the suggested report.");
        return;
      }
      
      showToast("Report delivered successfully!");
      setTimeout(() => location.reload(), 800);
    });
  });

  document.querySelectorAll(".status-select").forEach((select) => {
    setStatusTone(select);
    select.addEventListener("change", () => syncStatus(select.closest("tr")));
  });

  // Report upload listener for admins
  tableBody.querySelectorAll(".admin-report-input").forEach(input => {
    input.addEventListener("change", () => {
      const row = input.closest("tr");
      syncStatus(row, "Report file updated by admin.");
    });
  });

  // On page load: initialise all agency cells (add Save btn or collapse if pre-filled)
  tableBody.querySelectorAll("tr[data-request-id]").forEach((row) => {
    setupAgencyInputs(row);
  });

  if (searchInput) searchInput.addEventListener("input", debounce(() => {
    if (requestPagination) requestPagination.currentPage = 1;
    filterRows();
  }, 300));
  if (employeeSearchInput) {
    employeeSearchInput.addEventListener("input", debounce(() => {
      if (requestPagination) requestPagination.currentPage = 1;
      updateEmployeeSummary();
      filterRows();
    }, 300));
  }

  // Filter tab click handlers
  const filterTabContainer = document.getElementById("request-filter-tabs");
  if (filterTabContainer) {
    filterTabContainer.querySelectorAll(".filter-tab").forEach(tab => {
      tab.addEventListener("click", () => {
        activeFilter = tab.dataset.filter || "all";
        filterTabContainer.querySelectorAll(".filter-tab").forEach(t => t.classList.remove("active"));
        tab.classList.add("active");
        if (searchInput) searchInput.value = "";
        if (requestPagination) requestPagination.currentPage = 1;
        filterRows();
        updateFilterCounts();
      });
    });
  }

  const filterBtn = document.getElementById("filter-unassigned-btn");
  if (filterBtn) {
    filterBtn.addEventListener("click", () => {
      // Activate the Unassigned filter tab
      activeFilter = "unassigned";
      if (filterTabContainer) {
        filterTabContainer.querySelectorAll(".filter-tab").forEach(t => t.classList.remove("active"));
        const unassignedTab = filterTabContainer.querySelector('[data-filter="unassigned"]');
        if (unassignedTab) unassignedTab.classList.add("active");
      }
      if (searchInput) searchInput.value = "";
      if (requestPagination) requestPagination.currentPage = 1;
      filterRows();
      updateFilterCounts();
    });
  }

  const downloadBtn = document.getElementById("download-excel-btn");
  if (downloadBtn) {
    downloadBtn.addEventListener("click", () => {
      const headers = ["Request ID", "Submitted Date", "Due Date", "Client Name", "Target Name", "Zone", "Assigned To", "Agency Name", "Agency Activity", "Status"];
      const rowsData = [];
      
      tableBody.querySelectorAll("tr[data-request-id]").forEach((row) => {
        const requestId = row.dataset.requestId || "";
        const submittedDate = row.querySelector('.submitted-date-cell')?.innerText.trim() || "N/A";
        const dueDate = row.querySelector('.due-to-cell')?.innerText.trim() || "N/A";
        const clientName = row.querySelector('.client-cell')?.innerText.trim() || "";
        const targetName = row.querySelector('.target-cell')?.innerText.trim() || "";
        const zone = row.querySelector('.zone-cell')?.innerText.trim() || "N/A";
        const assignedTo = row.querySelector(".assigned-input")?.value.trim() || "Unassigned";
        
        let agencyNameText = "Standard";
        let agencyActivityText = "Standard";
        const agencyInput = row.querySelector(".agency-name-input");
        const activityInput = row.querySelector(".agency-activity-input");
        if (agencyInput && activityInput) {
          agencyNameText = agencyInput.value || "";
          agencyActivityText = activityInput.value || "";
        }
        
        const status = row.querySelector(".status-select")?.value || "Pending";
        
        rowsData.push([requestId, submittedDate, dueDate, clientName, targetName, zone, assignedTo, agencyNameText, agencyActivityText, status]);
      });
      
      let csvContent = "\ufeff"; // UTF-8 BOM for Excel
      csvContent += headers.map(h => `"${h.replace(/"/g, '""')}"`).join(",") + "\n";
      rowsData.forEach(row => {
        csvContent += row.map(cell => `"${cell.replace(/"/g, '""')}"`).join(",") + "\n";
      });
      
      const blob = new Blob([csvContent], { type: "text/csv;charset=utf-8;" });
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.setAttribute("href", url);
      link.setAttribute("download", `CRMPro_Requests_${new Date().toISOString().slice(0,10)}.csv`);
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
    });
  }

  // Initialize
  applyOverdueLogic();
  sortRows();
  updateEmployeeSummary();
  updateFilterCounts();
  filterRows();
  updateUnassignedBanner();

  requestPagination = window.initTablePagination({
    tableBodyId: "request-table-body",
    footerContainerId: "request-pagination-footer",
    itemsPerPage: defaultItemsPerPage
  });
});
