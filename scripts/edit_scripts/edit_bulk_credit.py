import re

with open('app.py', 'r', encoding='utf-8') as f:
    content = f.read()

# I want to modify the bulk upload credit logic.
# Wait, let me just find the `def create_user_request` and replace the bulk part.
old_bulk_logic = """    else:
        companies = parse_bulk_companies(form_data, upload_file)
        if not companies:
            raise ValueError("No companies found in bulk upload.")

        num_companies = len(companies)
        cost_per_company = 1

        if user_email and session.get("role") != "admin":
            user_data = REGISTERED_USERS.get(user_email)
            if not user_data:
                raise ValueError("User account not found.")

            current_balance = user_data.get("credits", 0)
            total_cost = num_companies * cost_per_company
            if current_balance < total_cost:
                raise ValueError(
                    f"Insufficient credits. You need {total_cost} credits "
                    f"to request reports for {num_companies} companies, but you have {current_balance} credits available."
                )

            # Deduct immediately from the user so we don't overspend if parallel requests happen
            user_data["credits"] = current_balance - total_cost
            save_single_user(user_email)"""

new_bulk_logic = """    else:
        companies = parse_bulk_companies(form_data, upload_file)
        if not companies:
            raise ValueError("No companies found in bulk upload.")

        num_companies = len(companies)
        
        # Check if 3rd party vendors check is toggled
        check_3rd_party = form_data.get("check_3rd_party") == "on"
        cost_per_company = 3 if check_3rd_party else 1

        if user_email and session.get("role") != "admin":
            user_data = REGISTERED_USERS.get(user_email)
            if not user_data:
                raise ValueError("User account not found.")

            current_balance = user_data.get("credits", 0)
            total_cost = num_companies * cost_per_company
            if current_balance < total_cost:
                raise ValueError(
                    f"Insufficient credits. You need {total_cost} credits "
                    f"to request reports for {num_companies} companies, but you have {current_balance} credits available."
                )

            # Deduct immediately from the user so we don't overspend if parallel requests happen
            user_data["credits"] = current_balance - total_cost
            save_single_user(user_email)"""

if old_bulk_logic in content:
    content = content.replace(old_bulk_logic, new_bulk_logic)
    
    # Also need to update the deduction inside the loop to deduct `cost_per_company`
    # Replace the exact loop part.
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
    if old_loop_logic in content:
        content = content.replace(old_loop_logic, new_loop_logic)
        with open('app.py', 'w', encoding='utf-8') as f:
            f.write(content)
        print("Success")
    else:
        print("old_loop_logic not found")
else:
    print("old_bulk_logic not found")
