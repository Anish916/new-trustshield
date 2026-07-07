import re

with open('app.py', 'r', encoding='utf-8') as f:
    content = f.read()

remove_credits_route = '''
@app.route("/admin-remove-credits")
@admin_required
def admin_remove_credits():
    return render_template(
        "admin/remove_credits.html",
        users=admin_user_options(),
        recent_transactions=load_credit_transactions()[-8:][::-1],
    )

@app.route("/admin-remove-credits-submit", methods=["POST"])
@admin_required
def admin_remove_credits_submit():
    payload = request.form if request.form else (request.get_json(silent=True) or {})
    user_email = payload.get("user_email", "").strip().lower()
    reason = payload.get("reason", "").strip()
    reference_note = payload.get("reference_note", "").strip()
    
    try:
        credits_to_remove = int(payload.get("credits", "0"))
    except (TypeError, ValueError):
        credits_to_remove = 0
        
    if not user_email or user_email not in REGISTERED_USERS:
        return jsonify({"ok": False, "error": "Choose a registered user."}), 400
        
    if credits_to_remove <= 0:
        return jsonify({"ok": False, "error": "Enter credits greater than zero."}), 400
        
    user = REGISTERED_USERS[user_email]
    if user.get("credit_balance", 0) < credits_to_remove:
        return jsonify({"ok": False, "error": "User does not have enough credits to remove."}), 400
        
    user["credit_balance"] -= credits_to_remove
    
    log_credit_transaction(
        email=user_email,
        change=-credits_to_remove,
        new_balance=user["credit_balance"],
        desc=f"Credits removed by Admin. Reason: {reason}. Ref: {reference_note}"
    )
    save_single_user(user_email)
    
    return jsonify({"ok": True, "message": f"Successfully removed {credits_to_remove} credits."})
'''

idx = content.find('def admin_add_credits_submit():')
end_idx = content.find('@app.route', idx + 10)
if end_idx != -1:
    content = content[:end_idx] + remove_credits_route + '\n\n' + content[end_idx:]
    with open('app.py', 'w', encoding='utf-8') as f:
        f.write(content)
