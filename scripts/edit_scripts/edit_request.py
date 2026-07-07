import re

with open('templates/user/request.html', 'r', encoding='utf-8') as f:
    content = f.read()

toggle_html = '''
          <!-- BULK 3RD PARTY CHECK -->
          <div class="form-group bulk-request-field" hidden>
            <label for="check-3rd-party">
              ADDITIONAL SERVICES
            </label>
            <div class="field-row">
              <span class="field-icon material-symbols-outlined">
                account_tree
              </span>
              <div class="field-control">
                <label class="flex items-center gap-3 cursor-pointer p-3 border border-slate-200 rounded-xl hover:bg-slate-50 transition-colors">
                  <input type="checkbox" id="check-3rd-party" name="check_3rd_party" class="w-5 h-5 text-red-600 rounded border-slate-300 focus:ring-red-500">
                  <div class="flex flex-col">
                    <span class="font-medium text-slate-900">Check 3rd-party vendors</span>
                    <span class="text-xs text-slate-500">Adds deep analysis of vendor relationships (+2 credits per company)</span>
                  </div>
                </label>
              </div>
            </div>
          </div>
'''

# Find the end of BULK EXCEL FILE div, which is around <!-- BULK EXCEL FILE --> and </div>\n\n          </div>
# Let's insert before <input id="bulk-rows-json"
content = content.replace('<input id="bulk-rows-json"', toggle_html + '\n          <input id="bulk-rows-json"')

with open('templates/user/request.html', 'w', encoding='utf-8') as f:
    f.write(content)
