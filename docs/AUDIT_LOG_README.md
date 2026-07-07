# Employee Audit Log Implementation

## Overview
An audit log system has been implemented to track all employee actions in the CRM system. Admins can now view a complete record of what employees have done, including:

- **Request Creation**: When an employee creates a new request (single or bulk)
- **Request Delivery**: When an employee delivers a completed request with details
- **Request Updates**: When statuses or information are modified

## Features

### Data Logged
Each audit log entry captures:
- **Timestamp**: When the action occurred (UTC)
- **Employee Name & Email**: Who performed the action
- **Action Type**: The type of operation (CREATE_REQUEST, DELIVER_REQUEST)
- **Details**: Specific information about what was done:
  - Request ID
  - Target company
  - Service type
  - Priority level
  - Risk score, industry, state, business age (for deliveries)
  - Any other relevant data

### Storage
- Audit logs are stored in `data/audit_log.json`
- Each entry is a complete record with timestamp and full details
- Entries are sorted by timestamp (newest first) in the admin interface

## How to Access

### Admin Interface
1. Go to `/admin-audit-log` to view the audit log page
2. The page displays all employee actions in a sortable table
3. Click "View Details" on any row to see the complete JSON data

### API Endpoint
- **GET** `/admin-audit-log-api` - Returns JSON array of audit log entries
  - Requires admin authentication
  - Response: `{"ok": true, "entries": [...]}`

## Implementation Details

### Functions Added to app.py

#### `load_audit_log()`
Loads audit log entries from the JSON file.

#### `save_audit_log(entries)`
Saves audit log entries to the JSON file.

#### `log_audit_entry(action, employee_email, details)`
Logs a new entry to the audit trail. Called automatically when:
- Employee creates a request (single or bulk)
- Employee delivers a completed request

### Routes Added

#### `/admin-audit-log` (GET)
Renders the audit log HTML page for admins.

#### `/admin-audit-log-api` (GET)
API endpoint returning audit log entries as JSON.

## Example Audit Log Entry

```json
{
  "timestamp": "2026-06-24T10:42:47.252+05:30",
  "action": "CREATE_REQUEST",
  "employee_email": "employee@example.com",
  "employee_name": "John Doe",
  "details": {
    "request_id": "REQ-1234",
    "company": "ABC Corporation",
    "service": "Company Verification",
    "priority": "High"
  }
}
```

## Admin Dashboard Link
A new "Audit Log" menu item has been added to the admin sidebar navigation, accessible from any admin page.

## Integration Points

### Auto-Logging Occurs At:
1. **Employee Request Creation** (`create_user_request()`)
   - Logged when request is saved
   - Captures request ID, company, service, priority

2. **Employee Request Delivery** (`employee_task_deliver()`)
   - Logged when task is marked as delivered
   - Captures all delivery details including risk score, industry, state, business age

## Future Enhancements
- Add filtering by employee, date range, or action type
- Export audit logs to CSV
- Real-time notifications to admins of employee activities
- Separate logs for admin actions
- Search functionality within audit logs
