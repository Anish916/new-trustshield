import json
from pathlib import Path

def migrate():
    data_dir = Path("project/data")
    users_file = data_dir / "users.json"
    tx_file = data_dir / "credit_transactions.json"
    
    if not users_file.exists() or not tx_file.exists():
        print("Required data files not found.")
        return
        
    with users_file.open("r", encoding="utf-8") as f:
        users = json.load(f)
        
    with tx_file.open("r", encoding="utf-8") as f:
        transactions = json.load(f)
        
    existing_init_txs = {
        tx.get("transaction_id") 
        for tx in transactions 
        if tx.get("transaction_id", "").startswith("INIT-GRANT-")
    }
    
    migrated_transactions = list(transactions)
    added_any = False
    
    for email, user in users.items():
        init_tx_id = f"INIT-GRANT-{email}"
        if init_tx_id not in existing_init_txs:
            print(f"Creating initial grant transaction for user: {email}")
            init_tx = {
                "created_at": "2026-06-01T00:00:00.000000+00:00",
                "admin": "System",
                "user_email": email,
                "username": user.get("username", "User"),
                "company": user.get("company", "Company"),
                "credits_added": 1000,
                "credits_deducted": 0,
                "previous_balance": 0,
                "available_balance": 1000,
                "amount_received": 0.0,
                "transaction_id": init_tx_id,
                "transaction_type": "addition",
                "credits_valid_till": ""
            }
            migrated_transactions.append(init_tx)
            added_any = True
            
    if added_any:
        # Sort chronologically by created_at
        migrated_transactions.sort(key=lambda x: x.get("created_at", ""))
        
        # Rebuild running available balance for all transactions chronologically
        user_balances = {}
        for tx in migrated_transactions:
            email = tx.get("user_email")
            if email not in user_balances:
                user_balances[email] = 0
                
            tx["previous_balance"] = user_balances[email]
            if tx.get("transaction_type") == "deduction":
                user_balances[email] -= int(tx.get("credits_deducted") or 0)
            else:
                user_balances[email] += int(tx.get("credits_added") or 0)
            tx["available_balance"] = user_balances[email]
            
        print("\nRecalculation complete. Final balances:")
        for email, bal in user_balances.items():
            expected = users[email].get("credit_balance")
            print(f"  {email}: Recalculated={bal}, Expected={expected}")
            if bal != expected:
                print(f"  WARNING: Mismatch for {email}! Updating users.json to match recalculated balance.")
                users[email]["credit_balance"] = bal
                
        # Write back to files
        with tx_file.open("w", encoding="utf-8") as f:
            json.dump(migrated_transactions, f, indent=2)
            
        with users_file.open("w", encoding="utf-8") as f:
            json.dump(users, f, indent=2)
            
        print("\nMigration complete. Data files updated successfully.")
    else:
        print("All users already have initial credit grant transactions.")

if __name__ == "__main__":
    migrate()
