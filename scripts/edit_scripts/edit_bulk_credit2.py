import re

with open('app.py', 'r', encoding='utf-8') as f:
    content = f.read()

# Part 1: replace required_credits = num_companies * 1
old_credits_logic = """        num_companies = len(companies)
        required_credits = num_companies * 1

        # Credit validation and deduction for all companies in the bulk upload
        if user_email and user_email in REGISTERED_USERS:"""

new_credits_logic = """        num_companies = len(companies)
        check_3rd_party = form_data.get("check_3rd_party") == "on"
        cost_per_company = 3 if check_3rd_party else 1
        required_credits = num_companies * cost_per_company

        # Credit validation and deduction for all companies in the bulk upload
        if user_email and user_email in REGISTERED_USERS:"""

content = content.replace(old_credits_logic, new_credits_logic)


# Part 2: update loop deduction logic
old_loop_logic = """                deduction = {
                    "created_at": iso_utc_now(),
                    "admin": "System",
                    "user_email": user_email,
                    "username": user_data.get("username", ""),
                    "company": user_data.get("company", ""),
                    "credits_added": 0,
                    "credits_deducted": 1,
                    "previous_balance": current_balance - (idx * 1),
                    "available_balance": current_balance - ((idx + 1) * 1),
                    "amount_received": 0,
                    "transaction_id": request_id,
                    "transaction_type": "deduction",
                    "credits_valid_till": "",
                }"""

new_loop_logic = """                deduction = {
                    "created_at": iso_utc_now(),
                    "admin": "System",
                    "user_email": user_email,
                    "username": user_data.get("username", ""),
                    "company": user_data.get("company", ""),
                    "credits_added": 0,
                    "credits_deducted": cost_per_company,
                    "previous_balance": current_balance - (idx * cost_per_company),
                    "available_balance": current_balance - ((idx + 1) * cost_per_company),
                    "amount_received": 0,
                    "transaction_id": request_id,
                    "transaction_type": "deduction",
                    "credits_valid_till": "",
                }"""

content = content.replace(old_loop_logic, new_loop_logic)

with open('app.py', 'w', encoding='utf-8') as f:
    f.write(content)
