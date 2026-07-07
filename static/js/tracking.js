document.addEventListener("DOMContentLoaded", () => {
  const params = new URLSearchParams(window.location.search);
  let requestId = params.get("request_id");
  
  const liveStatus = document.getElementById("user-live-status");
  const statusBadge = document.getElementById("user-status-badge");
  const statusDetail = document.getElementById("user-status-detail");
  const requestIdNode = document.getElementById("user-request-id");
  const targetCompanyNode = document.getElementById("user-target-company");
  const targetCodeNode = document.getElementById("user-target-code");
  const clientNameNode = document.getElementById("user-client-name");
  const reportLinkNode = document.getElementById("user-report-link");
  const metadataDownloadBtn = document.getElementById("metadata-download-btn");
  const timelineSteps = document.querySelectorAll(".timeline-step");
  const progressLine = document.querySelector(".timeline-progress");

  // Search & List elements
  const searchInput = document.getElementById("target-search");
  const searchResults = document.getElementById("search-results");
  const requestList = document.getElementById("request-list");
  const sidebarSearch = document.getElementById("sidebar-search");

  // Sidebar toggle elements (hamburger menu)
  const sidebarToggle = document.getElementById("sidebar-toggle");
  const mobileSidebarToggle = document.getElementById("mobile-sidebar-toggle");
  const sidebarBackdrop = document.getElementById("sidebar-backdrop");
  const sidebarPanel = document.querySelector(".request-sidebar");
  
  let userRequests = [];
  let pollInterval = null;

  const statusMap = {
    "Pending": 1,
    "Assigned": 2,
    "In Progress": 2,
    "Risk Analysis": 2,
    "data analysis": 2,
    "Report Generated": 3,
    "Report completed": 3,
    "Delivered": 4,
    "Fulfilled": 4,
    "Completed": 4
  };

  const updateUI = (record) => {
    const status = record.status || "Pending";
    let stepIndex = statusMap[status] || 1;
    
    // If it's Assigned but not yet assigned to a specific worker, keep it as Request Received (Step 1)
    if (status === "Assigned" && (!record.assigned_to || record.assigned_to.toLowerCase() === "unassigned")) {
      stepIndex = 1;
    }

    const isCompleted = (status === "Delivered" || status === "Fulfilled" || status === "Completed");

    // Update text labels
    if (liveStatus) {
      let displayStatus = status;
      if (status === "In Progress" || status === "Risk Analysis" || status === "data analysis" || (status === "Assigned" && record.assigned_to && record.assigned_to.toLowerCase() !== "unassigned")) {
        displayStatus = "Data Analysis";
      } else if (status === "Report Generated" || status === "Report completed") {
        displayStatus = "Report Completed";
      }
      liveStatus.textContent = displayStatus;
      const dot = liveStatus.parentElement.querySelector(".status-dot");
      if (dot) {
        const s = (status || "").toLowerCase();
        if (s === "delivered" || s === "completed" || s === "fulfilled") {
          dot.style.background = "#22c55e";
          dot.style.boxShadow = "0 0 0 6px rgba(34, 197, 94, 0.12)";
        } else if (["in progress", "risk analysis", "data analysis"].includes(s) || s === "assigned") {
          dot.style.background = "#f59e0b";
          dot.style.boxShadow = "0 0 0 6px rgba(245, 158, 11, 0.12)";
        } else if (s === "report generated" || s === "report completed") {
          dot.style.background = "#3b82f6";
          dot.style.boxShadow = "0 0 0 6px rgba(59, 130, 246, 0.12)";
        } else {
          dot.style.background = "#94a3b8";
          dot.style.boxShadow = "0 0 0 6px rgba(148, 163, 184, 0.12)";
        }
      }
    }
    
    if (statusDetail) statusDetail.textContent = isCompleted ? "Delivered" : "In Progress";
    
    if (requestIdNode) requestIdNode.textContent = record.request_id || requestId || "No request selected";
    if (targetCompanyNode) targetCompanyNode.textContent = record.target || "Target not available";
    if (targetCodeNode) targetCodeNode.textContent = record.target_company_code || "N/A";
    if (clientNameNode) clientNameNode.textContent = record.client || "Client not available";
    
    if (reportLinkNode && record.report_url) {
      reportLinkNode.innerHTML = `<a href="${record.report_url}" class="download-link" style="color: #ef4444; font-weight: 800; text-decoration: none; border-bottom: 2px solid #ef4444;">Download ${record.report || "Report"}</a>`;
    } else if (reportLinkNode && record.report && record.report !== "Awaiting upload") {
      reportLinkNode.textContent = record.report;
    } else if (reportLinkNode) {
      reportLinkNode.textContent = "Awaiting Report Upload";
    }
    if (metadataDownloadBtn) {
      if (record.report_url) {
        metadataDownloadBtn.href = record.report_url;
        metadataDownloadBtn.setAttribute("download", "");
        metadataDownloadBtn.removeAttribute("hidden");
      } else {
        metadataDownloadBtn.href = "#";
        metadataDownloadBtn.setAttribute("hidden", "");
      }
    }

    const timeline = document.querySelector(".timeline");
    if (timeline) {
      timeline.classList.toggle("completed", isCompleted);
    }
    const timelineCard = document.querySelector(".timeline-card");
    if (timelineCard) {
      timelineCard.classList.toggle("completed", isCompleted);
    }

    // Update timeline steps
    timelineSteps.forEach((step, index) => {
      const stepPos = index + 1;
      step.classList.remove("active", "current");
      
      const icon = step.querySelector(".step-icon");
      if (icon) icon.classList.remove("pulse");

      const label = step.querySelector("p");

      if (stepPos < stepIndex) {
        step.classList.add("active");
        if (label) label.textContent = "Completed";
      } else if (stepPos === stepIndex) {
        step.classList.add("current");
        if (!isCompleted) {
          if (icon) icon.classList.add("pulse");
          if (label) label.textContent = "In Progress";
        } else {
          step.classList.add("active");
          if (label) label.textContent = "Completed";
        }
      } else {
        if (label) label.textContent = "Pending";
      }
    });

    // Update progress bar width
    if (progressLine) {
      const totalSteps = timelineSteps.length;
      let percentage = 0;
      
      if (isCompleted) {
        percentage = 100;
      } else if (stepIndex > 1) {
        percentage = ((stepIndex - 1) / (totalSteps - 1)) * 100;
      }
      
      const visualWidth = (percentage / 100) * 84;
      progressLine.style.width = `${visualWidth}%`;
    }

    // Update active class in sidebar
    document.querySelectorAll(".request-item").forEach(item => {
      item.classList.toggle("active", item.dataset.id === record.request_id);
    });
  };

  const showEmptyState = () => {
    if (liveStatus) liveStatus.textContent = "No request selected";
    if (requestIdNode) requestIdNode.textContent = "No request selected";
    if (targetCompanyNode) targetCompanyNode.textContent = "Select a request";
    if (targetCodeNode) targetCodeNode.textContent = "N/A";
    if (clientNameNode) clientNameNode.textContent = "Choose a report to view live delivery.";
    if (reportLinkNode) reportLinkNode.textContent = "No report available";
    if (metadataDownloadBtn) metadataDownloadBtn.setAttribute("hidden", "");
    if (progressLine) progressLine.style.width = "0%";
    
    const timeline = document.querySelector(".timeline");
    if (timeline) {
      timeline.classList.remove("completed");
    }
    const timelineCard = document.querySelector(".timeline-card");
    if (timelineCard) {
      timelineCard.classList.remove("completed");
    }
    
    timelineSteps.forEach(step => {
      step.classList.remove("active", "current");
      const label = step.querySelector("p");
      if (label) label.textContent = "Pending";
    });
  };

  const fetchStatus = async () => {
    if (!requestId) {
      showEmptyState();
      return;
    }

    try {
      const response = await fetch(`/request-status/${requestId}`);
      if (!response.ok) return;

      const record = await response.json();
      updateUI(record);
    } catch (error) {
      console.warn("Could not load request status", error);
    }
  };

  const renderRequestList = (requests) => {
    if (!requestList) return;
    
    if (!requests.length) {
      requestList.innerHTML = `<div class="list-skeleton">No requests found</div>`;
      return;
    }

    requestList.innerHTML = requests.map(req => {
      let displayStatus = req.status || "Pending";
      if (displayStatus === "In Progress" || displayStatus === "Risk Analysis" || displayStatus === "data analysis" || (displayStatus === "Assigned" && req.assigned_to && req.assigned_to.toLowerCase() !== "unassigned")) {
        displayStatus = "Data Analysis";
      } else if (displayStatus === "Report Generated" || displayStatus === "Report completed") {
        displayStatus = "Report Completed";
      }
      const isHighPriority = req.priority && req.priority.toLowerCase() === 'high';
      const priorityClass = isHighPriority ? 'high-priority' : '';
      
      let pillText = displayStatus;
      const statusClass = (() => {
        const s = (req.status || "").toLowerCase();
        if (s === "delivered" || s === "completed" || s === "fulfilled") return "status-delivered";
        if (["in progress", "risk analysis", "data analysis"].includes(s) || (s === "assigned" && req.assigned_to && req.assigned_to.toLowerCase() !== "unassigned")) return "status-processing";
        if (s === "report generated" || s === "report completed") {
          pillText = "Generated";
          return "status-completed";
        }
        return "status-pending";
      })();

      // Robust date formatting fallback to ensure date is always present and consistently structured
      const dateStr = (() => {
        if (req.created_at_date) return req.created_at_date;
        if (req.created_at) {
          try {
            const dt = new Date(req.created_at);
            if (!isNaN(dt.getTime())) {
              return dt.toISOString().split('T')[0];
            }
          } catch (e) {}
        }
        return "-";
      })();

      const reqId = req.request_id || "-";
      const targetName = req.target || "Unnamed Target";

      return `
        <div class="request-item ${req.request_id === requestId ? 'active' : ''} ${priorityClass}" data-id="${reqId}">
          <strong>${targetName}</strong>
          <span class="request-id-label">ID: ${reqId}</span>
          <div class="request-date-row">
            <span>Date: ${dateStr}</span>
            <span class="status-pill ${statusClass}">${pillText}</span>
          </div>
        </div>
      `;
    }).join("");
  };

  const fetchUserRequests = async () => {
    try {
      const response = await fetch("/user-requests");
      if (!response.ok) return;
      userRequests = await response.json();
      renderRequestList(userRequests);
    } catch (error) {
      console.warn("Could not load user requests", error);
    }
  };

  const renderSearchResults = (results) => {
    if (!results.length) {
      searchResults.innerHTML = `<div class="result-item"><span>No results found</span></div>`;
    } else {
      searchResults.innerHTML = results.map(req => {
        let displayStatus = req.status || "Pending";
        if (displayStatus === "In Progress" || displayStatus === "Risk Analysis" || displayStatus === "data analysis" || (displayStatus === "Assigned" && req.assigned_to && req.assigned_to.toLowerCase() !== "unassigned")) {
          displayStatus = "Data Analysis";
        } else if (displayStatus === "Report Generated" || displayStatus === "Report completed") {
          displayStatus = "Report Completed";
        }
        const isHighPriority = req.priority && req.priority.toLowerCase() === 'high';
        const priorityClass = isHighPriority ? 'high-priority' : '';
        return `
          <div class="result-item ${priorityClass}" data-id="${req.request_id}">
            <strong>${req.target || "Unknown Target"}</strong>
            <span>ID: ${req.request_id} • Date: ${req.created_at_date || ''} • Status: ${displayStatus}</span>
          </div>
        `;
      }).join("");
    }
    searchResults.hidden = false;
  };

  // EVENT LISTENERS
  if (searchInput) {
    searchInput.addEventListener("input", (e) => {
      const val = e.target.value.toLowerCase().trim();
      if (!val) {
        searchResults.hidden = true;
        return;
      }

      const filtered = userRequests.filter(req => 
        (req.target || "").toLowerCase().includes(val) || 
        (req.request_id || "").toLowerCase().includes(val) ||
        (req.target_company_code || "").toLowerCase().includes(val)
      );
      renderSearchResults(filtered);
    });
  }

  // SIDEBAR SEARCH: filters the request-list panel
  if (sidebarSearch) {
    sidebarSearch.addEventListener("input", (e) => {
      const val = e.target.value.toLowerCase().trim();
      if (!val) {
        renderRequestList(userRequests);
        return;
      }
      const filtered = userRequests.filter(req =>
        (req.target              || "").toLowerCase().includes(val) ||
        (req.request_id          || "").toLowerCase().includes(val) ||
        (req.target_company_code || "").toLowerCase().includes(val)
      );
      renderRequestList(filtered);
    });
  }

  document.addEventListener("click", (e) => {
    const resultItem = e.target.closest(".result-item");
    if (resultItem && resultItem.dataset.id) {
      selectRequest(resultItem.dataset.id);
      searchResults.hidden = true;
      searchInput.value = "";
      return;
    }

    const listItem = e.target.closest(".request-item");
    if (listItem && listItem.dataset.id) {
      selectRequest(listItem.dataset.id);
      return;
    }

    if (searchResults && !searchResults.contains(e.target) && e.target !== searchInput) {
      searchResults.hidden = true;
    }
  });

  function selectRequest(id) {
    requestId = id;
    const newUrl = new URL(window.location);
    newUrl.searchParams.set("request_id", requestId);
    window.history.pushState({}, "", newUrl);

    if (pollInterval) clearInterval(pollInterval);
    fetchStatus();
    pollInterval = setInterval(fetchStatus, 5000);
  }

  // SIDEBAR TOGGLE (HAMBURGER MENU)
  const isMobileView = () => window.matchMedia("(max-width: 700px)").matches;

  const closeMobileSidebar = () => {
    if (sidebarPanel) sidebarPanel.classList.remove("open");
    if (sidebarBackdrop) sidebarBackdrop.classList.remove("active");
  };

  if (sidebarToggle && sidebarPanel) {
    sidebarToggle.addEventListener("click", () => {
      if (isMobileView()) {
        const isOpen = sidebarPanel.classList.toggle("open");
        if (sidebarBackdrop) sidebarBackdrop.classList.toggle("active", isOpen);
        sidebarToggle.setAttribute("aria-expanded", String(isOpen));
      } else {
        const isCollapsed = sidebarPanel.classList.toggle("collapsed");
        sidebarToggle.setAttribute("aria-expanded", String(!isCollapsed));
      }
    });
  }

  if (mobileSidebarToggle && sidebarPanel) {
    mobileSidebarToggle.addEventListener("click", () => {
      sidebarPanel.classList.add("open");
      if (sidebarBackdrop) sidebarBackdrop.classList.add("active");
    });
  }

  if (sidebarBackdrop) {
    sidebarBackdrop.addEventListener("click", closeMobileSidebar);
  }

  window.addEventListener("resize", () => {
    if (!sidebarPanel) return;
    if (isMobileView()) {
      sidebarPanel.classList.remove("collapsed");
    } else {
      closeMobileSidebar();
    }
  });

  // INITIAL LOAD
  fetchUserRequests();
  fetchStatus();

  if (requestId) {
    pollInterval = setInterval(fetchStatus, 5000);
  }
});