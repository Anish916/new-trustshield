document.addEventListener("DOMContentLoaded", () => {
  const form = document.getElementById("incoming-record-form");
  const tableBody = document.getElementById("incoming-record-body");
  const searchInput = document.getElementById("incoming-search");
  const recordCount = document.getElementById("record-count");
  const toast = document.getElementById("incoming-toast");

  function showToast(message) {
    if (!toast) return;
    toast.textContent = message;
    toast.style.display = "block";
    setTimeout(() => {
      toast.style.display = "none";
    }, 3000);
  }

  const updateCount = () => {
    const visibleRows = Array.from(tableBody.querySelectorAll("tr")).filter(
      (row) => row.style.display !== "none"
    );
    recordCount.textContent = String(visibleRows.length);
  };

  const escapeHtml = (value) =>
    String(value || "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#039;");

  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    const data = new FormData(form);
    
    const submitBtn = form.querySelector('button[type="submit"]');
    submitBtn.disabled = true;
    submitBtn.innerHTML = '<span class="material-symbols-outlined animate-spin">sync</span> Saving...';

    try {
      const response = await fetch("/admin-add-incoming-record", {
        method: "POST",
        headers: {
          'X-CSRF-Token': window.csrfToken || ""
        },
        body: data
      });
      const result = await response.json();

      if (result.ok) {
        const record = result.record;
        const row = document.createElement("tr");

        row.innerHTML = `
          <td>${escapeHtml(record.request_id)}</td>
          <td>${escapeHtml(record.created_at_display || record.created_at)}</td>
          <td>${escapeHtml(record.client)}</td>
          <td>${escapeHtml(record.target)}</td>
          <td>${escapeHtml(record.service)}</td>
          <td>${escapeHtml(record.quantity)}</td>
          <td>${escapeHtml(record.value)}</td>
          <td>${escapeHtml(record.agency)}</td>
          <td>${escapeHtml(record.agency_secondary || "N/A")}</td>
          <td>${escapeHtml(record.agency_cost)}</td>
          <td>${escapeHtml(record.assigned_to)}</td>
          <td>${escapeHtml(record.remark)}</td>
        `;

        tableBody.prepend(row);
        form.reset();
        showToast(`Case ${record.request_id} added and assigned.`);
        updateCount();
      } else if (result.duplicate) {
        showDuplicateModal(result.existing_id, result.existing_status);
      } else {
        showToast("Error: " + (result.error || "Could not save record"));
      }
    } catch (error) {
      console.error(error);
      showToast("Server error. Please try again.");
    } finally {
      submitBtn.disabled = false;
      submitBtn.innerHTML = '<span class="material-symbols-outlined">add_circle</span> Submit';
    }
  });

  searchInput.addEventListener("input", () => {
    const term = searchInput.value.trim().toLowerCase();
    tableBody.querySelectorAll("tr").forEach((row) => {
      row.style.display = row.innerText.toLowerCase().includes(term) ? "" : "none";
    });
    updateCount();
  });

  updateCount();

  window.initTablePagination({
    tableBodyId: "incoming-record-body",
    footerContainerId: "incoming-pagination-footer",
    itemsPerPage: 10
  });
});

/* ── Duplicate Request Modal ─────────────────────────────────── */
function showDuplicateModal(existingId, existingStatus) {
  // Remove any old modal first
  const old = document.getElementById("duplicate-req-modal");
  if (old) old.remove();

  const overlay = document.createElement("div");
  overlay.id = "duplicate-req-modal";
  overlay.style.cssText = `
    position: fixed; inset: 0; z-index: 9999;
    display: flex; align-items: center; justify-content: center;
    background: rgba(15, 23, 42, 0.55);
    backdrop-filter: blur(4px);
    animation: fadeInOverlay 0.2s ease;
  `;

  overlay.innerHTML = `
    <style>
      @keyframes fadeInOverlay { from { opacity: 0; } to { opacity: 1; } }
      @keyframes slideUpModal  { from { opacity: 0; transform: translateY(24px) scale(0.97); } to { opacity: 1; transform: translateY(0) scale(1); } }
      #duplicate-req-modal .dup-modal-box {
        background: #ffffff;
        border-radius: 18px;
        box-shadow: 0 24px 64px rgba(15,23,42,0.22), 0 4px 16px rgba(15,23,42,0.10);
        padding: 36px 40px 28px;
        max-width: 420px;
        width: 90%;
        text-align: center;
        animation: slideUpModal 0.25s cubic-bezier(0.34,1.56,0.64,1);
        position: relative;
      }
      #duplicate-req-modal .dup-icon-wrap {
        width: 64px; height: 64px;
        border-radius: 50%;
        background: linear-gradient(135deg, #fef3c7 0%, #fde68a 100%);
        display: flex; align-items: center; justify-content: center;
        margin: 0 auto 18px;
        box-shadow: 0 4px 16px rgba(245,158,11,0.2);
      }
      #duplicate-req-modal .dup-icon-wrap .material-symbols-outlined {
        font-size: 32px; color: #d97706;
      }
      #duplicate-req-modal .dup-title {
        font-size: 18px; font-weight: 700; color: #0f172a; margin-bottom: 8px;
      }
      #duplicate-req-modal .dup-subtitle {
        font-size: 13.5px; color: #64748b; line-height: 1.55; margin-bottom: 22px;
      }
      #duplicate-req-modal .dup-badge {
        display: inline-flex; align-items: center; gap: 8px;
        background: #f1f5f9; border: 1px solid #e2e8f0;
        border-radius: 8px; padding: 10px 16px; margin-bottom: 24px;
        font-size: 13px; color: #334155; font-weight: 500;
      }
      #duplicate-req-modal .dup-badge strong { color: #1e40af; font-weight: 700; }
      #duplicate-req-modal .dup-badge .status-pill {
        background: #fef9c3; color: #713f12; border-radius: 6px;
        padding: 2px 8px; font-size: 11px; font-weight: 600; border: 1px solid #fde68a;
      }
      #duplicate-req-modal .dup-ok-btn {
        width: 100%; padding: 12px;
        background: linear-gradient(135deg, #3b82f6 0%, #2563eb 100%);
        color: white; border: none; border-radius: 10px;
        font-size: 14px; font-weight: 700; cursor: pointer;
        transition: opacity 0.15s, transform 0.15s;
        box-shadow: 0 4px 14px rgba(37,99,235,0.3);
      }
      #duplicate-req-modal .dup-ok-btn:hover { opacity: 0.92; transform: translateY(-1px); }
      #duplicate-req-modal .dup-ok-btn:active { transform: translateY(0); }
    </style>
    <div class="dup-modal-box" role="alertdialog" aria-modal="true" aria-labelledby="dup-modal-title">
      <div class="dup-icon-wrap">
        <span class="material-symbols-outlined">warning</span>
      </div>
      <p class="dup-title" id="dup-modal-title">Request Already Exists</p>
      <p class="dup-subtitle">
        A request for this <strong>client–target pair</strong> is already active
        in the system. Duplicate requests cannot be submitted manually.
      </p>
      <div class="dup-badge">
        <span class="material-symbols-outlined" style="font-size:16px;color:#3b82f6;">receipt_long</span>
        Request&nbsp;<strong>#${escapeModalText(existingId)}</strong>
        &nbsp;&mdash;&nbsp;
        <span class="status-pill">${escapeModalText(existingStatus)}</span>
      </div>
      <button class="dup-ok-btn" id="dup-modal-ok-btn">Got it</button>
    </div>
  `;

  document.body.appendChild(overlay);

  const close = () => {
    overlay.style.opacity = "0";
    overlay.style.transition = "opacity 0.18s ease";
    setTimeout(() => overlay.remove(), 180);
  };

  document.getElementById("dup-modal-ok-btn").addEventListener("click", close);
  overlay.addEventListener("click", (e) => { if (e.target === overlay) close(); });
  document.addEventListener("keydown", function onKey(e) {
    if (e.key === "Escape") { close(); document.removeEventListener("keydown", onKey); }
  });
}

function escapeModalText(value) {
  return String(value || "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}
