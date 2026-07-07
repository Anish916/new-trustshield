document.addEventListener("DOMContentLoaded", () => {
  const searchInput = document.getElementById("admin-user-search");
  const userList = document.getElementById("admin-user-list");
  const userButtons = userList ? Array.from(userList.querySelectorAll(".user-result")) : [];
  const selectedEmail = document.getElementById("selected-user-email");
  const selectedName = document.getElementById("selected-user-name");
  const selectedMeta = document.getElementById("selected-user-meta");
  const selectedBalance = document.getElementById("selected-balance");
  const form = document.getElementById("add-credits-form");
  const historyBody = document.getElementById("credit-history-body");
  const toast = document.getElementById("add-credit-toast");
  const submitButton = form ? form.querySelector(".credit-submit") : null;

  let toastTimer;

  const showToast = (message) => {
    if (!toast) return;
    toast.textContent = message;
    toast.classList.add("show");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => toast.classList.remove("show"), 2600);
  };

  const escapeHtml = (value) =>
    String(value || "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#039;");

  const formatAmount = (value) => {
    const amount = Number(value || 0);
    return amount.toLocaleString("en-IN", {
      minimumFractionDigits: 2,
      maximumFractionDigits: 2,
    });
  };

  const updateSubmitState = () => {
    if (submitButton) submitButton.disabled = !selectedEmail.value;
  };

  const selectUser = (button) => {
    userButtons.forEach((item) => item.classList.remove("active"));
    button.classList.add("active");

    selectedEmail.value = button.dataset.userEmail || "";
    selectedName.textContent = button.dataset.userName || "Selected user";
    selectedMeta.textContent = `${button.dataset.userCompany || "Company"} | ${
      button.dataset.userEmail || ""
    }`;
    selectedBalance.textContent = `${button.dataset.userBalance || 0} credits`;
    updateSubmitState();
  };

  const filterUsers = () => {
    const term = (searchInput?.value || "").trim().toLowerCase();
    userButtons.forEach((button) => {
      const matches = (button.dataset.search || "").toLowerCase().includes(term);
      button.hidden = !matches;
    });
  };

  userButtons.forEach((button) => {
    button.addEventListener("click", () => selectUser(button));
  });

  if (searchInput) searchInput.addEventListener("input", filterUsers);

  if (form) {
    form.addEventListener("submit", async (event) => {
      event.preventDefault();

      if (!selectedEmail.value) {
        showToast("Choose a user before adding credits.");
        return;
      }

      if (submitButton) submitButton.disabled = true;

      try {
        const response = await fetch("/admin-add-credits", {
          method: "POST",
          headers: {
            'X-CSRF-Token': window.csrfToken || ""
          },
          body: new FormData(form),
        });
        const result = await response.json();

        if (!response.ok || !result.ok) {
          showToast(result.error || "Could not add credits.");
          return;
        }

        if (result.redirect) {
          window.location.href = result.redirect;
          return;
        }

        const item = result.transaction;
        const activeUser = userButtons.find((button) => button.dataset.userEmail === item.user_email);
        if (activeUser) {
          activeUser.dataset.userBalance = String(item.available_balance);
          const balanceNode = activeUser.querySelector("em");
          if (balanceNode) balanceNode.textContent = `${item.available_balance} credits`;
        }
        selectedBalance.textContent = `${item.available_balance} credits`;

        const emptyRow = document.getElementById("empty-credit-history");
        if (emptyRow) emptyRow.remove();

        const row = document.createElement("tr");
        row.innerHTML = `
          <td><span>${escapeHtml(item.username)}</span><span>${escapeHtml(item.user_email)}</span></td>
          <td style="font-weight:400; color: #111827;">${escapeHtml(item.created_at_display || "-")}</td>
          <td>${escapeHtml(item.credits_added)}</td>
          <td>${escapeHtml(item.available_balance)}</td>
          <td>Rs ${formatAmount(item.amount_received)}</td>
          <td class="transaction-id">${escapeHtml(item.transaction_id)}</td>
          <td>${escapeHtml(item.credits_valid_till || "Not set")}</td>
        `;
        if (historyBody) historyBody.prepend(row);

        form.reset();
        selectedEmail.value = item.user_email;
        showToast(`${item.credits_added} credits added to ${item.username}.`);
      } catch (error) {
        showToast("Could not add credits. Try again.");
      } finally {
        updateSubmitState();
      }
    });
  }

  updateSubmitState();
});
