import re

with open('app.py', 'r', encoding='utf-8') as f:
    content = f.read()

route_code = '''
@app.route("/admin-delete-client", methods=["POST"])
@admin_required
def admin_delete_client():
    payload = request.get_json(silent=True) or {}
    email = payload.get("email")
    if not email or email not in REGISTERED_USERS:
        return jsonify({"ok": False, "error": "Client not found"}), 404

    # Delete from REGISTERED_USERS
    del REGISTERED_USERS[email]
    save_single_user(email)
    if postgres_enabled():
        try:
            with get_postgres_connection() as conn:
                conn.execute("DELETE FROM public.users WHERE email = %s", [email])
        except Exception as e:
            logger.error("Failed to delete client from PG: %s", e)
    
    # Archive requests instead of leaving orphaned
    reqs = load_request_statuses()
    changes_made = False
    for req_id, req in list(reqs.items()):
        if req.get("client") == email:
            req["client"] = email + "_deleted"
            req["status"] = "Archived"
            save_single_request_status(req)
            changes_made = True

    # Also check single files just in case
    log_audit_entry("DELETE_CLIENT", session.get("email", "admin"), f"Deleted client {email} and archived their requests.")
    
    # Optional: invalidate cache
    GLOBAL_CACHE.invalidate("admin_dashboard_stats")
    
    return jsonify({"ok": True})
'''

if 'def admin_delete_client' not in content:
    idx = content.find('def admin_client_overview')
    if idx != -1:
        content = content[:idx] + route_code + '\n' + content[idx:]
        with open('app.py', 'w', encoding='utf-8') as f:
            f.write(content)
