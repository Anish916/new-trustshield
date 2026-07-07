import re
import secrets
import string

def generate_code():
    return ''.join(secrets.choice(string.ascii_uppercase + string.digits) for _ in range(8))

with open('app.py', 'r', encoding='utf-8') as f:
    content = f.read()

# Update signup
signup_patch = '''
        "password_hash": generate_password_hash(form_data["password"]),
        "credit_balance": 0,  # Starting credits for new users
        "access_code": ''.join(__import__('secrets').choice(__import__('string').ascii_uppercase + __import__('string').digits) for _ in range(8)),
    }
'''
content = re.sub(
    r'"password_hash": generate_password_hash\(form_data\["password"\]\),\s*"credit_balance": 0,  # Starting credits for new users\s*\}',
    signup_patch.strip() + '\n    }',
    content
)

# Add code for generating missing access codes in dashboard_page
dash_patch = '''
    if not user.get("access_code"):
        user["access_code"] = ''.join(__import__('secrets').choice(__import__('string').ascii_uppercase + __import__('string').digits) for _ in range(8))
        save_single_user(email)
    
    return render_template(
        "user/dashboard.html",
        user_name=username,
        user_company=company,
        user_initial=initial,
        access_code=user["access_code"],
'''
content = re.sub(
    r'return render_template\(\s*"user/dashboard\.html",\s*user_name=username,\s*user_company=company,\s*user_initial=initial,',
    dash_patch.strip(),
    content
)

# Find client overview (probably admin_client_overview)
with open('app.py', 'w', encoding='utf-8') as f:
    f.write(content)
