import re

with open('templates/admin/client_overview.html', 'r', encoding='utf-8') as f:
    content = f.read()

delete_btn_html = '''
      <div class="flex flex-col gap-1 md:min-w-[340px]">
        <label for="client-select" class="text-xs font-semibold uppercase tracking-wider text-slate-400">Select client</label>
        <div class="flex items-center gap-2">
          <div class="relative flex-1">
            <span class="material-symbols-outlined absolute left-3 top-1/2 -translate-y-1/2 text-slate-400 pointer-events-none">corporate_fare</span>
            <select id="client-select"
                    class="w-full appearance-none pl-11 pr-10 py-3 rounded-xl border border-slate-200 bg-white shadow-sm text-slate-900 focus:ring-2 focus:ring-red-500 focus:border-red-500 cursor-pointer">
              {% if not users %}
              <option value="">No clients found</option>
              {% endif %}
              {% for user in users %}
              <option value="{{ user.email }}" {% if user.email == selected_email %}selected{% endif %}>
                {{ user.company or user.username or user.email }} — {{ user.username }} ({{ user.credit_balance }} credits)
              </option>
              {% endfor %}
            </select>
            <span class="material-symbols-outlined absolute right-3 top-1/2 -translate-y-1/2 text-slate-400 pointer-events-none">expand_more</span>
          </div>
          <button type="button" id="delete-client-btn" class="p-3 bg-red-50 text-red-600 hover:bg-red-100 hover:text-red-700 rounded-xl border border-red-100 transition-colors flex items-center justify-center disabled:opacity-50 disabled:cursor-not-allowed" title="Delete Client" disabled>
            <span class="material-symbols-outlined">delete_forever</span>
          </button>
        </div>
      </div>
'''

content = re.sub(r'<div class="flex flex-col gap-1 md:min-w-\[340px\]">.*?</div>\s*</div>', delete_btn_html + '\n    </div>', content, flags=re.DOTALL)

script_add = '''
    const deleteBtn = document.getElementById('delete-client-btn');
    if (deleteBtn && select) {
      function updateDeleteBtn() {
        deleteBtn.disabled = !select.value;
      }
      select.addEventListener('change', updateDeleteBtn);
      updateDeleteBtn();

      deleteBtn.addEventListener('click', function() {
        if (!select.value) return;
        if (confirm('Are you sure you want to completely delete this client and archive their requests? This action cannot be undone.')) {
          fetch('/admin-delete-client', {
            method: 'POST',
            headers: {
              'Content-Type': 'application/json',
              'X-CSRFToken': window.csrfToken || ''
            },
            body: JSON.stringify({ email: select.value })
          })
          .then(res => res.json())
          .then(data => {
            if (data.ok) {
              window.location.href = '/admin-client-overview';
            } else {
              alert(data.error || 'Failed to delete client');
            }
          })
          .catch(err => {
            console.error(err);
            alert('An error occurred.');
          });
        }
      });
    }
'''

content = content.replace("if (select) {", script_add + "\n    if (select) {")

with open('templates/admin/client_overview.html', 'w', encoding='utf-8') as f:
    f.write(content)
