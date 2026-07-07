import re
with open('templates/admin/remove_credits.html', 'r', encoding='utf-8') as f:
    content = f.read()

content = content.replace('Add Credits', 'Remove Credits')
content = content.replace('Add Credit', 'Remove Credit')
content = content.replace('admin-add-credits-submit', 'admin-remove-credits-submit')
content = content.replace('Amount Received', 'Reason for removal')
content = content.replace('amount_received', 'reason')
content = content.replace('Transaction ID', 'Reference Note')
content = content.replace('transaction_id', 'reference_note')
content = content.replace('type="number" step="0.01"', 'type="text"')
content = content.replace('Credits Added', 'Credits Removed')
content = content.replace('Credits added successfully', 'Credits removed successfully')
content = content.replace('credits_validity_months', 'hidden_validity_placeholder')

with open('templates/admin/remove_credits.html', 'w', encoding='utf-8') as f:
    f.write(content)
