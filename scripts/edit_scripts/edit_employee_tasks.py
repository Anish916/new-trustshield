import re

with open('templates/admin/employee_tasks.html', 'r', encoding='utf-8') as f:
    content = f.read()

stats_html = '''
    <!-- Stats Row -->
    <div class="grid grid-cols-2 md:grid-cols-4 gap-4 mb-8">
      <div class="bg-white p-4 rounded-xl shadow-sm border border-slate-100 flex flex-col justify-center">
        <span class="text-xs text-slate-500 uppercase tracking-wider font-semibold mb-1">Total Assigned</span>
        <span class="text-2xl font-semibold text-slate-900">{{ requests|length }}</span>
      </div>
      <div class="bg-white p-4 rounded-xl shadow-sm border border-slate-100 flex flex-col justify-center">
        <span class="text-xs text-slate-500 uppercase tracking-wider font-semibold mb-1">In Progress</span>
        <span class="text-2xl font-semibold text-amber-600">{{ requests | selectattr('status', 'equalto', 'In Progress') | list | length }}</span>
      </div>
      <div class="bg-white p-4 rounded-xl shadow-sm border border-slate-100 flex flex-col justify-center">
        <span class="text-xs text-slate-500 uppercase tracking-wider font-semibold mb-1">Completed</span>
        <span class="text-2xl font-semibold text-emerald-600">{{ requests | selectattr('status', 'in', ['Done', 'Delivered']) | list | length }}</span>
      </div>
      <div class="bg-white p-4 rounded-xl shadow-sm border border-slate-100 flex flex-col justify-center">
        <span class="text-xs text-slate-500 uppercase tracking-wider font-semibold mb-1">Overdue</span>
        <span class="text-2xl font-semibold text-red-600">{{ requests | selectattr('is_overdue', 'equalto', true) | list | length | default(0) }}</span>
      </div>
    </div>
'''

# Find the end of the header div and insert the stats_html
target_header_end = '''      </div>
    </div>'''

if target_header_end in content:
    content = content.replace(target_header_end, target_header_end + '\n' + stats_html, 1)
else:
    print("Header not found")

with open('templates/admin/employee_tasks.html', 'w', encoding='utf-8') as f:
    f.write(content)
