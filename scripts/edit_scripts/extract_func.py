import re

with open('app.py', 'r', encoding='utf-8') as f:
    content = f.read()
    
match = re.search(r'def create_user_request.*?bulk_file = \"\"', content, re.DOTALL)
if match:
    print(match.group(0))
