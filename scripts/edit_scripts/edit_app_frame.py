import re
with open('app.py', 'r', encoding='utf-8') as f:
    content = f.read()

frame_patch = '''
    if not user.get("access_code"):
        user["access_code"] = ''.join(__import__('secrets').choice(__import__('string').ascii_uppercase + __import__('string').digits) for _ in range(8))
        save_single_user(email)

    username = user.get("username") or "User"
    company = user.get("company") or "Company"
    initial = (username or company or "U").strip()[:1].upper()

    return render_template(
        "user/dashboard.html",
        embed=True,
        access_code=user["access_code"],
'''
content = re.sub(
    r'username = user\.get\("username"\) or "User".*?return render_template\(\s*"user/dashboard\.html",\s*embed=True,',
    frame_patch.strip(),
    content,
    flags=re.DOTALL
)

with open('app.py', 'w', encoding='utf-8') as f:
    f.write(content)
