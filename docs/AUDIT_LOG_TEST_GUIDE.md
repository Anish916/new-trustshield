# Audit Log Testing Guide

## How to Test the Audit Log Feature

### 1. Create a Request and Check Audit Log

**Steps:**
1. Log in as an employee
2. Create a new request (single request)
3. Fill in all required fields and submit
4. Log in as an admin
5. Go to `/admin-audit-log` page

**Expected Result:**
- New entry should appear in the audit log
- Action should show as "Created" (blue badge)
- Details should include:
  - Request ID
  - Company name
  - Service type
  - Priority level
  - Employee name and email

### 2. Deliver a Request and Check Audit Log

**Steps:**
1. Log in as an employee
2. Navigate to assigned tasks
3. Select a task and fill in the delivery details:
   - Risk Score
   - Industry Sector
   - State
   - Business Age
4. Click Deliver
5. Log in as an admin
6. Go to `/admin-audit-log`

**Expected Result:**
- New entry should appear with "Delivered" action (green badge)
- Details should include all delivery information
- Timestamp should be recent

### 3. API Testing

**Using curl or Postman:**

```bash
# Make sure you're logged in as admin first
curl -X GET "http://localhost:5000/admin-audit-log-api" \
  -H "Cookie: session=<your_session_cookie>"
```

**Expected Result:**
```json
{
  "ok": true,
  "entries": [
    {
      "timestamp": "2026-06-24T10:42:47.252+05:30",
      "action": "DELIVER_REQUEST",
      "employee_email": "emp@example.com",
      "employee_name": "John Doe",
      "details": {
        "request_id": "REQ-1283",
        "company": "ABC Corp",
        "risk_score": "Low",
        "industry_sector": "IT",
        "state": "Maharashtra",
        "business_age": "5 years"
      }
    },
    ...
  ]
}
```

### 4. Verify Audit Log File

**Location:**
```
finalatharva/NEW-FINAL/CRMPro-Frontend/CRMPro-Frontend/project/data/audit_log.json
```

**Expected Format:**
- JSON file with array of entries
- Each entry has timestamp, action, employee_email, employee_name, and details
- File should be created automatically on first audit event

### 5. UI Features to Verify

On the audit log page (`/admin-audit-log`):
- ✓ Table displays all entries
- ✓ Entries sorted by timestamp (newest first)
- ✓ Action badges show correct colors:
  - Blue for "Created"
  - Green for "Delivered"
  - Yellow for other updates
- ✓ "View Details" expands to show JSON
- ✓ Shows total record count
- ✓ Admin navigation links work
- ✓ Page is accessible only to admins

## Debug Tips

### If Audit Log is Empty
1. Check that employees have created/delivered requests
2. Verify the `data/` directory exists and is writable
3. Check browser console for JavaScript errors
4. Check server logs for Python errors

### If Entries Not Appearing
1. Verify employees are using the employee role (not admin)
2. Check that requests are actually being created/delivered
3. Look for exceptions in `log_audit_entry()` function
4. Verify AUDIT_LOG_FILE path is correct

### Checking Raw Data
```python
# From Flask shell
from pathlib import Path
import json

audit_file = Path("data/audit_log.json")
if audit_file.exists():
    with open(audit_file) as f:
        entries = json.load(f)
    print(json.dumps(entries, indent=2))
```

## What Gets Logged

### CREATE_REQUEST Action
- When: Employee creates a single or bulk request
- Details captured:
  - Request ID
  - Company name
  - Service type
  - Priority level

### DELIVER_REQUEST Action
- When: Employee marks a task as delivered
- Details captured:
  - Request ID
  - Company name
  - Risk score
  - Industry sector
  - State
  - Business age
  - Report year (if provided)

## Troubleshooting

| Issue | Solution |
|-------|----------|
| Admin can't see audit log page | Verify admin is logged in correctly, check /admin-dashboard works |
| No entries showing | Create a new request as employee, wait a few seconds, refresh audit log page |
| Timestamp is in UTC | This is intentional - use iso_utc_now() format, convert to local time as needed |
| Details showing null | Verify form data was submitted with request creation |
| Permission denied | Only admins can access audit log, not employees or public users |

