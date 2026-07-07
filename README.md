# CRMPro-Frontend: Credit Risk Management System

CRMPro-Frontend is a premium, high-performance web portal built with **Flask** and integrated with **Supabase** for enterprise credit risk evaluation and business intelligence reporting. 

The application facilitates submitting, tracking, and reviewing credit risk reports (single and bulk operations) for target companies, with dedicated access levels for both **Clients (Users)** and **Administrators/Employees**.

---

## 🚀 Key Features

### User Console (Client Dashboard)
- **Dashboard Overview**: Key metrics showcasing credit balances, total requests, completed analysis, and bulk uploads.
- **Single Request Submission**: Request risk reports by providing the target company details (name, city, state, pincode, etc.) with priority levels.
- **Bulk Request Submission**: Download excel template, upload multiple target companies at once, and queue them for processing.
- **Live Request Tracking**: Visual, interactive stepper timeline tracking the progress of requests:
  - **Step 1: Request Received** (Pending / Unassigned status)
  - **Step 2: Data Analysis** (In progress / Risk analysis status)
  - **Step 3: Report Completed** (Report generated/uploaded status)
  - **Step 4: Delivered** (Delivered / Fulfilled status)
- **Risk Reports Center**: Filterable and searchable grid containing all generated reports, delivery dates, and direct download links. Includes premium tables styled with clean segregating lines and highlighted headings.
- **Credit Store**: Buy credits to fund new report requests.

### Admin Console & Workflow Tools
- **Admin Dashboard**: Consolidated overview of system activity.
- **Request Log & Task Delegation**: Manage client submissions and assign them to specific analysts.
- **Employee Task Board**: Track reports that are generated or currently in data analysis.
- **Credit Adjustments**: Add, subtract, or audit customer credits with logging.
- **Company Directory**: Search and edit profiles of client firms.

---

## 🛠️ Tech Stack

- **Backend**: Python 3.x, Flask, `python-dotenv`
- **Frontend**: HTML5, Vanilla JavaScript, CSS3 (premium grid layouts, sticky navigation panels, and modern typography)
- **Database / Backend-as-a-Service**: Supabase client integration
- **File Management**: Excel parsing with Pandas, OpenPyXL, and XLrd
- **Local Fallback Storage**: Automated JSON files (`users.json`, `request_statuses.json`, `credit_transactions.json` under `project/data/`) that load when Supabase is disconnected.

---

## 📋 Environment Configuration

Create a `.env` file in the `project/` directory to configure the server and database credentials:

```env
# Flask configuration
FLASK_SECRET_KEY=your-flask-secret-key-here

# Supabase Integration
SUPABASE_URL=https://your-supabase-project-id.supabase.co
SUPABASE_KEY=your-supabase-public-anon-key
SUPABASE_SERVICE_ROLE_KEY=your-supabase-service-role-key

# Timezone (defaults to Asia/Kolkata)
APP_TIMEZONE=Asia/Kolkata

# Optional Database URL
DATABASE_URL=your-optional-postgres-database-url
```

---

## 🏃 Getting Started

### 1. Installation
Install the project dependencies using `pip`:
```bash
pip install -r requirements.txt
```

### 2. Run the Application
Start the Flask development server:
```bash
python app.py
```
The application will run locally at **`http://localhost:5000`** with debugging and auto-reload enabled.

---

## 📁 Directory Structure
```
project/
├── app.py                      # Main entrypoint and Flask server routes
├── requirements.txt            # Python library dependencies
├── .env                        # Local environment variables (Supabase secrets)
├── data/                       # Local database fallbacks & report files
│   ├── users.json              # Mapped local user profiles
│   ├── request_statuses.json   # Log of request entries and statuses
│   ├── credit_transactions.json # Record of user credit logs
│   ├── reports/                # Output HTML report files (e.g. REQ-1292-*)
│   └── bulk_uploads/           # Temporary directories for bulk files
├── static/                     # Assets and static client scripts
│   ├── css/                    # Custom stylesheets (tracking-premium, reports, typography)
│   └── js/                     # Component controllers (tracking, reports, navbar)
└── templates/                  # Jinja2 HTML views for user and admin panels
```