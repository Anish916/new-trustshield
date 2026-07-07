document.addEventListener("DOMContentLoaded", () => {
  function showButtonMessage(button, message, type = 'success') {
    const buttonContainer = button.parentNode;
    let msgEl = buttonContainer.querySelector('.button-message');
    if (!msgEl) {
      msgEl = document.createElement('div');
      msgEl.className = 'button-message';
      buttonContainer.appendChild(msgEl);
    }
    msgEl.textContent = message;
    msgEl.className = `button-message ${type}`;
    msgEl.style.display = 'block';
    setTimeout(() => {
      msgEl.style.display = 'none';
    }, 3000);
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

  // Handle file input changes
  document.querySelectorAll(".report-file-input").forEach(input => {
    input.addEventListener("change", debounce(() => {
      const row = input.closest("tr");
      const fileNameNode = row.querySelector(".report-file-name");
      if (input.files && input.files.length > 0) {
        fileNameNode.textContent = input.files[0].name;
      } else {
        fileNameNode.textContent = "Upload";
      }
    }, 200));
  });

  function buildFormDataFromRow(row) {
    const formData = new FormData();
    row.querySelectorAll("input, select, textarea").forEach(input => {
      if (input.name && !input.disabled) {
        if (input.type === 'file') {
          if (input.files && input.files.length > 0) {
            formData.append(input.name, input.files[0]);
          }
        } else if (input.type === 'checkbox' || input.type === 'radio') {
          if (input.checked) {
            formData.append(input.name, input.value);
          }
        } else {
          formData.append(input.name, input.value);
        }
      }
    });
    return formData;
  }

  // Handle Save Button Click
  document.querySelectorAll(".employee-task-save").forEach(button => {
    button.addEventListener("click", async (e) => {
      e.preventDefault();
      const row = button.closest(".employee-task-row");
      const formData = buildFormDataFromRow(row);
      
      button.disabled = true;
      button.innerHTML = '<span class="material-symbols-outlined rotating">sync</span> Saving...';

      try {
        const response = await fetch("/employee-task-update", {
          method: "POST",
          headers: {
            'X-CSRF-Token': window.csrfToken || ""
          },
          body: formData
        });

        if (!response.ok) throw new Error("Update failed");
        
        const result = await response.json();
        
        button.disabled = false;
        button.innerHTML = '<span class="material-symbols-outlined">check_circle</span> Save';
        button.style.background = "#2563eb";
        showButtonMessage(button, 'Saved successfully', 'success');
      } catch (error) {
        button.disabled = false;
        button.innerHTML = '<span class="material-symbols-outlined">save</span> Save';
        showButtonMessage(button, 'Could not save. Try again.', 'error');
      }
    });
  });

  // Re-enable button on form input
  document.querySelectorAll(".employee-task-row").forEach(row => {
    const enableButtons = () => {
      const saveBtn = row.querySelector(".employee-task-save");
      if (saveBtn && saveBtn.disabled) {
        saveBtn.disabled = false;
        saveBtn.innerHTML = '<span class="material-symbols-outlined">save</span> Save';
        saveBtn.style.background = "#2563eb";
      }
      const deliverBtn = row.querySelector(".employee-task-deliver");
      if (deliverBtn && deliverBtn.disabled) {
        deliverBtn.disabled = false;
        deliverBtn.innerHTML = '<span class="material-symbols-outlined">done_all</span> Deliver';
        deliverBtn.style.background = "#10b981";
      }
    };
    row.addEventListener("input", enableButtons);
    row.addEventListener("change", enableButtons);

    // Handle Deliver Button
    const deliverBtn = row.querySelector(".employee-task-deliver");
    if (deliverBtn) {
      deliverBtn.addEventListener("click", async (e) => {
        e.preventDefault();
        
        const formData = buildFormDataFromRow(row);
        
        // Validate mandatory fields
        const requiredFields = {
          'risk_score': 'Risk Score',
          'industry_sector': 'Entity',
          'sector': 'Industry',
          'state': 'State',
          'business_age': 'Age',
          'report_year': 'Year of Report'
        };
        for (const [field, label] of Object.entries(requiredFields)) {
          if (!formData.get(field) || formData.get(field).toString().trim() === "") {
            alert(`Please fill the required field: ${label}`);
            return;
          }
        }

        // Validate file upload
        const fileNameNode = row.querySelector(".report-file-name");
        if (!fileNameNode || fileNameNode.textContent.trim() === "Upload" || fileNameNode.textContent.trim() === "Awaiting upload") {
          alert("Please upload the report before delivering.");
          return;
        }

        if (!confirm("Are you sure you want to deliver this report to the customer?")) {
          return;
        }

        // Automatically set status to Delivered
        formData.set("status", "Delivered");
        
        const requestId = formData.get("request_id");

        deliverBtn.disabled = true;
        deliverBtn.innerHTML = '<span class="material-symbols-outlined rotating">sync</span> Delivering...';

        try {
          const response = await fetch("/employee-task-deliver", {
            method: "POST",
            headers: {
              'X-CSRF-Token': window.csrfToken || ""
            },
            body: formData
          });

          if (!response.ok) {
            const error = await response.json();
            throw new Error(error.error || "Delivery failed");
          }
          
          const result = await response.json();
          
          deliverBtn.disabled = true;
          deliverBtn.innerHTML = '<span class="material-symbols-outlined">done_all</span> Delivered';
          deliverBtn.style.background = "#10b981";
          showButtonMessage(deliverBtn, 'Delivered successfully', 'success');
        } catch (error) {
          deliverBtn.disabled = false;
          deliverBtn.innerHTML = '<span class="material-symbols-outlined">done_all</span> Deliver';
          showButtonMessage(deliverBtn, error.message || "Could not deliver. Try again.", 'error');
        }
      });
    }
  });

  // Search & Filter Logic
  const taskList = document.getElementById("employee-task-list");
  const taskSearchInput = document.getElementById("employee-task-search");
  const filterBtns = document.querySelectorAll(".filter-btn");
  let currentFilter = "all";

  function applyFilters() {
    if (!taskList) return;
    const term = taskSearchInput ? taskSearchInput.value.toLowerCase().trim() : "";
    const rows = taskList.querySelectorAll(".employee-task-row");
    
    rows.forEach(row => {
      const text = row.innerText.toLowerCase();
      const matchSearch = !term || text.includes(term);
      
      const statusSelect = row.querySelector(".status-select");
      const statusVal = statusSelect ? statusSelect.value : "";
      
      let matchFilter = true;
      if (currentFilter === "pending") {
        matchFilter = statusVal === "In Progress" || statusVal === "Assigned";
      } else if (currentFilter === "completed") {
        matchFilter = statusVal === "Report Generated";
      } else if (currentFilter === "delivered") {
        matchFilter = statusVal === "Delivered";
      }
      
      row.classList.toggle("hidden", !(matchSearch && matchFilter));
    });
  }

  if (taskSearchInput) {
    taskSearchInput.addEventListener("input", debounce(applyFilters, 300));
  }

  filterBtns.forEach(btn => {
    btn.addEventListener("click", () => {
      filterBtns.forEach(b => {
        b.classList.remove("bg-red-600", "text-white");
        b.classList.add("bg-white", "text-slate-600");
      });
      btn.classList.remove("bg-white", "text-slate-600");
      btn.classList.add("bg-red-600", "text-white");
      
      currentFilter = btn.dataset.filter;
      applyFilters();
    });
  });

  // Initialize Pagination
  window.initTablePagination({
    tableBodyId: "employee-task-list",
    rowSelector: ".employee-task-row",
    footerContainerId: "employee-task-pagination-footer",
    itemsPerPage: 10
  });
});
