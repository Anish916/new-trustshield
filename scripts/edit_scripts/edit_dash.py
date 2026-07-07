import re

with open('templates/user/dashboard.html', 'r', encoding='utf-8') as f:
    content = f.read()

target = '''      <div>
      <h1 class="overview-title" id="dashboard-overview-title">Overview</h1>
      <div class="overview-company">{{ user_company | default("Company") }}</div>
      </div>'''

replacement = '''      <div>
      <h1 class="overview-title" id="dashboard-overview-title">Overview</h1>
      <div class="overview-company" style="display: flex; align-items: center; gap: 8px;">
          {{ user_company | default("Company") }}
          {% if access_code %}
          <span style="font-size: 0.75em; background: rgba(255,255,255,0.2); padding: 2px 8px; border-radius: 4px; border: 1px solid rgba(255,255,255,0.4); white-space: nowrap;">Code: {{ access_code }}</span>
          {% endif %}
      </div>
      </div>'''

content = content.replace(target, replacement)

with open('templates/user/dashboard.html', 'w', encoding='utf-8') as f:
    f.write(content)
