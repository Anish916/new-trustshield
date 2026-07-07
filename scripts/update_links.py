from pathlib import Path
import glob

BASE_DIR = Path(__file__).parent.parent
auth_dir = BASE_DIR / "templates" / "auth"
user_dir = BASE_DIR / "templates" / "user"

# 1. Update Auth templates
for html_file in glob.glob(str(auth_dir / "*.html")):
    with open(html_file, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Replace links
    content = content.replace('href="#">Privacy Policy</a>', 'href="/privacy-policy">Privacy Policy</a>')
    content = content.replace('href="#">Terms of Service</a>', 'href="/disclaimer">Disclaimer</a>')
    content = content.replace('href="#">FAQ</a>', 'href="/faq">FAQ</a>')
    
    # Checkbox in signup.html
    content = content.replace('href="https://crm-pro.in/privacy-policy"', 'href="/privacy-policy"')
    
    with open(html_file, 'w', encoding='utf-8') as f:
        f.write(content)

# 2. Update User templates
for html_file in glob.glob(str(user_dir / "*.html")):
    with open(html_file, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Disclaimer button link
    content = content.replace('href="#" style="color: #94a3b8; text-decoration: none; font-weight: 400; font-size: 13px; transition: all 0.2s;" onmouseover', 'href="/disclaimer" style="color: #94a3b8; text-decoration: none; font-weight: 400; font-size: 13px; transition: all 0.2s;" onmouseover')
    
    with open(html_file, 'w', encoding='utf-8') as f:
        f.write(content)

print("Updated links in templates.")
