document.addEventListener("DOMContentLoaded", () => {
  const searchInput = document.getElementById("credit-log-search");
  const tableBody = document.getElementById("credit-log-table-body");
  const emptyRow = document.getElementById("credit-log-empty-row");
  const resultCount = document.getElementById("credit-log-result-count");
  const toast = document.getElementById("credit-log-toast");
  const rows = tableBody
    ? Array.from(tableBody.querySelectorAll("tr[data-search]"))
    : [];

  let toastTimer;

  const showToast = (message) => {
    if (!toast) return;

    toast.textContent = message;
    toast.classList.add("show");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => toast.classList.remove("show"), 2200);
  };

  const updateResults = () => {
    const term = searchInput ? searchInput.value.trim().toLowerCase() : "";
    let visibleCount = 0;

    rows.forEach((row) => {
      const haystack = row.dataset.search.toLowerCase();
      const isVisible = haystack.includes(term);
      row.hidden = !isVisible;
      if (isVisible) visibleCount += 1;
    });

    if (emptyRow) {
      emptyRow.classList.toggle("hidden", visibleCount !== 0);
    }

    if (resultCount) {
      resultCount.textContent = `Showing ${visibleCount} of ${rows.length} results`;
    }
  };

  if (searchInput) {
    searchInput.addEventListener("input", updateResults);
  }

  document.querySelectorAll("[data-credit-action]").forEach((button) => {
    button.addEventListener("click", () => {
      const action = button.dataset.creditAction;
      showToast(
        action === "export"
          ? "CSV export is not enabled yet."
          : "Use search to filter visible transactions."
      );
    });
  });

  rows.forEach((row) => {
    row.addEventListener("mouseenter", () => {
      const action = row.querySelector(".credit-row-action");
      if (action) action.style.opacity = "1";
    });
  });

  updateResults();

  // Initialize Pagination
  window.initTablePagination({
    tableBodyId: "credit-log-table-body",
    footerContainerId: "credit-pagination-footer",
    itemsPerPage: 10
  });
});
