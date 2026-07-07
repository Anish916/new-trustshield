document.addEventListener("DOMContentLoaded", async () => {
      const container = document.getElementById("report-list-container");

      try {
        const response = await fetch("/user-requests");
        if (!response.ok) throw new Error("Failed to fetch");

        const requests = await response.json();

        const getSortValue = (req) => {
          const priority = (req.priority || "").trim().toLowerCase();
          const isHigh = priority === "high" ? 2 : 0;
          
          let isOverdue = 0;
          const status = (req.status || "").trim().toLowerCase();
          const isCompleted = ["delivered", "completed", "resolved"].includes(status);
          
          if (req.due_to && !isCompleted) {
            const dueToDt = new Date(req.due_to);
            if (dueToDt && new Date() > dueToDt) {
              isOverdue = 1;
            }
          }
          
          return isHigh || isOverdue;
        };

        const sortRequests = (list) => {
          return list.sort((a, b) => {
            const valA = getSortValue(a);
            const valB = getSortValue(b);
            if (valA !== valB) {
              return valB - valA;
            }
            const dateA = a.created_at || "";
            const dateB = b.created_at || "";
            return dateB.localeCompare(dateA);
          });
        };

        if (requests.length > 0) {
          const excelBtn = document.getElementById("export-excel-btn");
          if (excelBtn) {
            excelBtn.style.display = "flex";
            excelBtn.onclick = () => {
              const headers = [
                "ReqID",
                "ReqDate",
                "TargetCode",
                "TargetName",
                "City",
                "State",
                "Pin",
                "Status",
                "RequestedType",
                "ReceivedType",
                "ReportURL",
                "DeliveryDate"
              ];
              
              const csvRows = [];
              csvRows.push(headers.join(","));
              
              const sorted = sortRequests([...requests]);
              
              sorted.forEach(req => {
                let displayStatus = req.status || "Pending";
                if (displayStatus === "In Progress" || displayStatus === "Risk Analysis" || displayStatus === "data analysis") {
                  displayStatus = "data analysis";
                } else if (displayStatus === "Report Generated" || displayStatus === "Report completed") {
                  displayStatus = "Report completed";
                }
                
                const hasFile = req.report_url && req.report_url !== "" && !req.report_url.includes("bulk-upload-download");
                const isDelivered = req.status === "Delivered" || req.status === "Completed" || req.status === "Fulfilled" || hasFile;
                const deliveryDate = isDelivered ? (req.updated_at_date || req.created_at_date || "-") : "-";
                const reportUrl = hasFile ? `${window.location.origin}${req.report_url}` : "-";
                const requestedTypeCsv = req.photo_option === 'without_photos' ? 'Without Photos' : 'With Photos';
                const receivedTypeCsv = req.photo_option === 'without_photos' ? 'Not Available' : (req.photo_status === 'Present' ? 'Available' : (req.photo_status === 'Absent' ? 'Not Available' : 'Pending'));
                
                const row = [
                  req.request_id || "-",
                  req.created_at_date || "-",
                  req.target_company_code ? `#${req.target_company_code}` : "-",
                  req.target || "-",
                  req.city || "-",
                  req.state || "-",
                  req.pincode || req.pin || "-",
                  displayStatus,
                  requestedTypeCsv,
                  receivedTypeCsv,
                  reportUrl,
                  deliveryDate
                ];
                
                const escaped = row.map(val => {
                  const stringVal = String(val);
                  if (stringVal.includes(",") || stringVal.includes('"') || stringVal.includes("\n") || stringVal.includes("\r")) {
                    return `"${stringVal.replace(/"/g, '""')}"`;
                  }
                  return stringVal;
                });
                
                csvRows.push(escaped.join(","));
              });
              
              const csvContent = "\ufeff" + csvRows.join("\n");
              const blob = new Blob([csvContent], { type: "text/csv;charset=utf-8;" });
              const url = URL.createObjectURL(blob);
              const link = document.createElement("a");
              link.setAttribute("href", url);
              link.setAttribute("download", `Risk_Reports_${new Date().toISOString().slice(0, 10)}.csv`);
              link.style.visibility = "hidden";
              document.body.appendChild(link);
              link.click();
              document.body.removeChild(link);
            };
          }
        }

        if (requests.length === 0) {
          container.innerHTML = `
            <div class="empty-state" style="text-align: center; padding: 40px;">
              <span class="material-symbols-outlined" style="font-size: 48px; color: #cbd5e1;">search_off</span>
              <p style="color: #64748b; margin-top: 10px;">No reports found. Submit a request to get started.</p>
            </div>
          `;
          return;
        }

        container.innerHTML = `
          <div class="risk-report-table-scroll">
            <table class="risk-report-table">
              <thead>
                <tr>
                  <th>REQ ID</th>
                  <th>REQ DATE</th>
                  <th>TARGET CODE</th>
                  <th>TARGET NAME</th>
                  <th>CITY</th>
                  <th>STATE</th>
                  <th>PIN</th>
                  <th>STATUS</th>
                  <th>REQUESTED TYPE</th>
                  <th>ON SITE VERIFICATION</th>
                  <th>DOWNLOAD REPORT</th>
                  <th>DELIVERY DATE</th>
                </tr>
              </thead>
              <tbody id="risk-report-table-body"></tbody>
            </table>
          </div>
          <div id="risk-report-pagination-footer"></div>
        `;
        const tableBody = document.getElementById("risk-report-table-body");

        sortRequests(requests);
        // ── Stat cards ──────────────────────────────────────────
const statTotal      = document.getElementById("stat-total");
const statDelivered  = document.getElementById("stat-delivered");
const statInProgress = document.getElementById("stat-inprogress");
const statBulk       = document.getElementById("stat-bulk");

const countDelivered  = requests.filter(r => {
  const s = (r.status || "").toLowerCase();
  return s === "delivered" || s === "completed" || s === "fulfilled" || (r.report_url && r.report_url !== "");
}).length;
const countInProgress = requests.filter(r => {
  const s = (r.status || "").toLowerCase();
  return s === "in progress" || s === "risk analysis" || s === "data analysis";
}).length;
const countBulk = requests.filter(r =>
  (r.request_id || "").toUpperCase().startsWith("BULK")
).length;

if (statTotal)      statTotal.textContent      = requests.length;
if (statDelivered)  statDelivered.textContent  = countDelivered;
if (statInProgress) statInProgress.textContent = countInProgress;
if (statBulk)       statBulk.textContent       = countBulk;

// ── State dropdown ───────────────────────────────────────
const stateSelect = document.getElementById("rrc-filter-state");
if (stateSelect) {
  const uniqueStates = [...new Set(
    requests.map(r => (r.state || "").trim()).filter(Boolean)
  )].sort();
  uniqueStates.forEach(s => {
    const opt = document.createElement("option");
    opt.value = s.toLowerCase();
    opt.textContent = s;
    stateSelect.appendChild(opt);
  });
}
// ────────────────────────────────────────────────────────
        requests.forEach((req) => {
          const hasFile = req.report_url && req.report_url !== "" && !req.report_url.includes("bulk-upload-download");
          const row = document.createElement("tr");
          if (req.priority && req.priority.toLowerCase() === 'high') {
            row.classList.add("high-priority-row");
          }

          
const targetCode = req.target_company_code ? `<span class="target-code-badge">#${req.target_company_code}</span>` : "";
          let displayStatus = req.status || "Pending";
          if (displayStatus === "In Progress" || displayStatus === "Risk Analysis" || displayStatus === "data analysis") {
            displayStatus = "data analysis";
          } else if (displayStatus === "Report Generated" || displayStatus === "Report completed") {
            displayStatus = "Report completed";
          }

          const isDelivered = req.status === "Delivered" || req.status === "Completed" || req.status === "Fulfilled" || hasFile;
          const deliveryDate = isDelivered ? (req.updated_at_date || req.created_at_date || "-") : "-";
          const requestedType = req.photo_option === 'without_photos' ? 'Without Photos' : 'With Photos';
          const receivedType = req.photo_option === 'without_photos' ? 'Not Available' : (req.photo_status === 'Present' ? 'Available' : (req.photo_status === 'Absent' ? 'Not Available' : 'Pending'));
          const statusClass = (() => {
  const s = (req.status || "").toLowerCase();
  if (s === "pending") return "status-pending";
  if (s === "delivered" || s === "completed" || s === "fulfilled") return "status-delivered";
  if (["in progress", "risk analysis", "data analysis"].includes(s)) return "status-processing";
  if (s === "report generated" || s === "report completed") return "status-completed";
  if (req.report_url && req.report_url !== "") return "status-ready";
  return "status-pending";
})();
          row.innerHTML = `
            <td><span>${req.request_id || "-"}</span></td>
            <td>${req.created_at_date || "-"}</td>
            <td>${targetCode || "-"}</td>
            <td>${req.target || "-"}</td>
            <td>${req.city || "-"}</td>
            <td>${req.state || "-"}</td>
            <td>${req.pincode || req.pin || "-"}</td>
            <td>
            <span class="status-badge ${statusClass}"><span class="status-dot"></span>${displayStatus}</span>
            </td>
            <td><span style="font-size: 12px; font-weight: 600; color: #475569; background: #f1f5f9; padding: 4px 8px; border-radius: 4px;">${requestedType}</span></td>
            <td><span style="font-size: 12px; font-weight: 600; color: ${receivedType === 'Available' ? '#059669' : (receivedType === 'Not Available' ? '#ea580c' : '#94a3b8')}; background: ${receivedType === 'Available' ? '#d1fae5' : (receivedType === 'Not Available' ? '#ffedd5' : '#f1f5f9')}; padding: 4px 8px; border-radius: 4px;">${receivedType}</span></td>
            <td>
             ${hasFile ? `<a href="${req.report_url}" class="report-download-btn"><span class="material-symbols-outlined">download</span>Download</a>` : `<span style="color: #94a3b8; font-size: 12px; font-style: italic;">Processing...</span>`}  </td>
            <td>${deliveryDate}</td>
          `;

          tableBody.appendChild(row);
        });


// ── Filter dropdowns ─────────────────────────────────────
const applyFilters = () => {
  const statusVal = (document.getElementById("rrc-filter-status")?.value || "").toLowerCase();
  const stateVal  = (document.getElementById("rrc-filter-state")?.value || "").toLowerCase();
  const searchVal = (document.getElementById("report-search-input")?.value || "").trim().toLowerCase();

  const rows = tableBody.querySelectorAll("tr");
  rows.forEach(tr => {
    const text = tr.textContent.toLowerCase();
    const matchSearch = !searchVal || text.includes(searchVal);
    const matchStatus = !statusVal || text.includes(statusVal);
    const matchState  = !stateVal  || text.includes(stateVal);
    tr.classList.toggle("hidden", !(matchSearch && matchStatus && matchState));
  });

  if (window.reportsPagination) {
    window.reportsPagination.currentPage = 1;
    window.reportsPagination.update();
  }
};

document.getElementById("rrc-filter-status")?.addEventListener("change", applyFilters);
document.getElementById("rrc-filter-state")?.addEventListener("change", applyFilters);

// Wrap existing search listener to also run applyFilters
const existingSearchInput = document.getElementById("report-search-input");
if (existingSearchInput) {
  existingSearchInput.addEventListener("input", applyFilters);
}

document.getElementById("rrc-reset-btn")?.addEventListener("click", () => {
  const si = document.getElementById("report-search-input");
  const fs = document.getElementById("rrc-filter-status");
  const fst = document.getElementById("rrc-filter-state");
  if (si)  si.value  = "";
  if (fs)  fs.value  = "";
  if (fst) fst.value = "";
  applyFilters();
});
// ────────────────────────────────────────────────────────
        window.reportsPagination = window.initTablePagination({
          tableBodyId: "risk-report-table-body",
          footerContainerId: "risk-report-pagination-footer",
          itemsPerPage: 10
        });
      } catch (error) {
        console.error("Error loading reports:", error);
        container.innerHTML = `
          <div class="empty-state" style="text-align: center; padding: 40px;">
            <span class="material-symbols-outlined" style="font-size: 48px; color: #ef4444;">error</span>
            <p style="color: #64748b; margin-top: 10px;">Error loading reports. Please try again later.</p>
          </div>
        `;
      }
    });