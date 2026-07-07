import re

with open('app.py', 'r', encoding='utf-8') as f:
    content = f.read()

# Replace save_registered_users with save_single_user for single requests
content = content.replace(
    'user_data["credit_balance"] = current_balance - 1\n            save_registered_users()',
    'user_data["credit_balance"] = current_balance - 1\n            save_single_user(user_email)'
)

# Replace save_registered_users with save_single_user for bulk requests
content = content.replace(
    'user_data["credit_balance"] = current_balance - required_credits\n            save_registered_users()',
    'user_data["credit_balance"] = current_balance - required_credits\n            save_single_user(user_email)'
)

with open('app.py', 'w', encoding='utf-8') as f:
    f.write(content)
