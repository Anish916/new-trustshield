import re

with open('app.py', 'r', encoding='utf-8') as f:
    content = f.read()

replacement = '''def log_audit_entry(action, employee_email, details):
    """Log an employee action to the audit log"""
    try:
        entries = load_audit_log()
        
        name = REGISTERED_USERS.get(employee_email, {}).get("username")
        if not name:
            staff = load_staff_accounts()
            for s in staff:
                if s.get("email") == employee_email:
                    name = s.get("name")
                    break
        if not name:
            name = "Unknown"
            
        entry = {
            "timestamp": iso_utc_now(),
            "action": action,
            "employee_email": employee_email,
            "employee_name": name,
            "details": details
        }
        entries.append(entry)
        save_audit_log(entries)
    except Exception as e:
        logger.error("Error logging audit entry: %s", e)'''

content = re.sub(r'def log_audit_entry\(action, employee_email, details\):.*?logger\.error\(\"Error logging audit entry: %s\", e\)', replacement, content, flags=re.DOTALL)

with open('app.py', 'w', encoding='utf-8') as f:
    f.write(content)
