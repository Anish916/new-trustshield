// Handle inline form replacements for editing details
    document.addEventListener("DOMContentLoaded", () => {
      const lineItems = document.querySelectorAll(".account-line-item");

      lineItems.forEach(item => {
        const triggerBtn = item.querySelector(".edit-trigger-btn");
        if (!triggerBtn) return;

        triggerBtn.addEventListener("click", () => {
          const field = item.dataset.field;
          const label = item.dataset.label;
          const currentValue = item.dataset.value;
          
          let inputType = "text";
          if (field === "email") inputType = "email";
          if (field === "password") inputType = "password";

          const originalHTML = item.innerHTML;

          // Render Inline Editing Form
          item.innerHTML = `
            <div class="flex flex-col gap-2 w-full flex-1">
              <span class="text-xs text-slate-400 font-semibold uppercase tracking-wider">${label}</span>
              <div class="flex items-center gap-2 mt-1 w-full">
                <input type="${inputType}" class="edit-input flex-1 px-3 py-1.5 text-sm font-medium border border-slate-300 rounded-lg outline-none focus:border-slate-800 transition-colors" 
                       placeholder="Enter new ${label.toLowerCase()}" value="${field === 'password' ? '' : currentValue}">
                <button type="button" class="save-btn px-4 py-1.5 bg-red-500 hover:bg-red-600 text-white text-xs font-bold rounded-lg transition-colors">Save</button>
                <button type="button" class="cancel-btn px-3 py-1.5 bg-slate-100 hover:bg-slate-200 text-slate-600 text-xs font-bold rounded-lg transition-colors">Cancel</button>
              </div>
            </div>
          `;

          const input = item.querySelector(".edit-input");
          input.focus();

          // Cancel Action Listener
          item.querySelector(".cancel-btn").addEventListener("click", () => {
            item.innerHTML = originalHTML;
            // Re-bind listeners for this specific node
            location.reload();
          });

          // Save Action Listener
          item.querySelector(".save-btn").addEventListener("click", async () => {
            const newValue = input.value.trim();

            if ((field === "company" || field === "email" || field === "password") && !newValue) {
              alert(`${label} cannot be empty.`);
              return;
            }

            try {
              const response = await fetch("/update-profile", {
                method: "POST",
                headers: { 
                  "Content-Type": "application/json",
                  "X-CSRF-Token": window.csrfToken || ""
                },
                body: JSON.stringify({ [field]: newValue })
              });

              const result = await response.json();
              if (response.ok && result.ok) {
                alert(result.message || "Updated successfully!");
                location.reload();
              } else {
                alert(result.error || "Failed to update profile details.");
              }
            } catch (err) {
              console.error(err);
              alert("Error updating profile details. Please try again.");
            }
          });
        });
      });
    });