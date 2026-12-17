# Local Freelance Time Tracker — Project Documentation

## 1. Purpose

A simple, reliable, offline-capable local application to manually log freelance work hours, prevent data loss using a local SQLite database with automated and manual backups, and generate professional CSV and PDF timesheets for billing.

---

## 2. Finalized Requirements (v1.0)

### 2.1 Core Architecture & Data Safety

* **App type:** Lightweight local web application running on your machine and accessed via browser (`http://127.0.0.1:5000`).
* **Primary storage:** Local **SQLite database file** (`timesheet.db`) stored directly on disk so data lives in a real file independent of browser cache.
* **Backup & Restore:**
  * Automatic daily backup copies of `timesheet.db` into a dedicated `backups/` folder (`timesheet_auto_YYYY-MM-DD.db`).
  * One-click manual **Backup DB** download (`timesheet_backup_YYYYMMDD_HHMMSS.db`).
  * **Restore DB** option in the UI that automatically creates a pre-restore safety snapshot before overwriting the current database.

### 2.2 Project Management

* Ability to add new projects.
* Ability to set and persist a **default project** (automatically pre-selected when logging a new entry; the first project added is automatically set as default).
* Project editing, archiving, and deletion are **not required**.

### 2.3 Time Logging (Manual Only)

* **No timer** — manual entry only.
* **Fields per entry:**
  * **Project** (defaults to the saved default project)
  * **Date** (date picker, defaults to today)
  * **Hours** (accepts **either** decimal like `1.5` **or** `HH:MM` format like `1:30`, normalized and stored consistently as float hours)
  * **Tags** (supports **both** picking from existing reusable tags via suggestion chips and typing new free-text comma-separated tags, which are saved for reuse)
  * **Description** (task notes/details)

### 2.4 Viewing, Filtering & Entry Actions

* **Date filters:** `Weekly`, `Monthly`, `Custom` (start & end date), and `All Time`.
* **Additional filters:** Filter by **Project** and **Tag** (combinable with date filters).
* **Summary metric:** Live calculation and display of **Total Hours** for the currently filtered view.
* **Row actions:**
  * **Edit** an existing entry (loads it into the form for updating).
  * **Delete** an entry (with a confirmation prompt to prevent accidental loss).
  * **Copy** an entry (opens the entry form pre-filled with the copied task's details and today's date so you can adjust before saving).

### 2.5 Billing Export

* **Export CSV:** Exports the currently filtered entries along with a **Total Hours** summary row.
* **Export PDF Timesheet (Professional Layout):**
  * Modal to enter configurable header metadata: **Your Name / Freelancer Details**, **Client Name**, **Billing Period Label**, and **Optional Notes**.
  * Clean, formatted table of entries (Date, Project, Tags, Description, Hours).
  * Prominent **Total Hours** footer.
  * Uses the currently applied filters so you can generate client- or period-specific timesheets cleanly.

### 2.6 Non-Functional Requirements

* Works completely offline after initial setup.
* Clean, fast, minimal UI with zero clutter.
* Input validation (prevents empty/invalid dates or negative/malformed hours).

---

## 3. Tech Stack

| Layer | Technology | Purpose |
| :--- | :--- | :--- |
| **Backend** | Python 3.12 + Flask (`3.0.3`) | Lightweight local web server & REST API |
| **Database** | SQLite 3 (`timesheet.db`) | Zero-config, file-based persistent local storage |
| **PDF Generation** | ReportLab (`4.2.5`) | Professional A4 PDF timesheet export |
| **CSV Export** | Python built-in `csv` module | Standard CSV timesheet export |
| **Frontend** | HTML5, CSS3, Vanilla JavaScript | Single-page UI served from `templates/index.html` |

---

## 4. Database Schema

1. **`projects`**

   * `id` (`INTEGER PRIMARY KEY AUTOINCREMENT`)
   * `name` (`TEXT UNIQUE NOT NULL`)
   * `is_default` (`INTEGER NOT NULL DEFAULT 0`)

2. **`tags`**

   * `id` (`INTEGER PRIMARY KEY AUTOINCREMENT`)
   * `name` (`TEXT UNIQUE NOT NULL`)

3. **`entries`**

   * `id` (`INTEGER PRIMARY KEY AUTOINCREMENT`)
   * `project_id` (`INTEGER NOT NULL`, Foreign Key → `projects.id`)
   * `entry_date` (`TEXT NOT NULL`, ISO `YYYY-MM-DD`)
   * `hours` (`REAL NOT NULL`)
   * `tags` (`TEXT DEFAULT ''`)
   * `description` (`TEXT DEFAULT ''`)
   * `created_at` (`TEXT DEFAULT CURRENT_TIMESTAMP`)

---

## 5. Project Structure

```text
time_tracker/
├── requirements.txt      # Flask & ReportLab dependencies
├── app.py                # Backend server, SQLite logic, API routes, CSV/PDF export, backups
├── timesheet.db          # Auto-created on first run (primary SQLite database)
├── backups/              # Auto-created folder for daily/manual/pre-restore .db backups
└── templates/
    └── index.html        # Frontend UI (projects, entry form, filters, table, PDF modal)
```

---

## 6. What We Have Done So Far

1. **Requirements Gathering:** Drafted and refined the requirements through iterative Q&A, confirming local-first reliability, manual entry, dual hours format (`1.5` / `1:30`), reusable + free-text tags, filtering, CSV/PDF billing exports, and no need for project editing/deletion.
2. **Architecture & Stack Selection:** Selected **Python (Flask) + SQLite** for a simple, fault-free, file-based local setup.
3. **Full Implementation:** Created all three application files (`requirements.txt`, `app.py`, `templates/index.html`) implementing all confirmed requirements.
4. **Packaging:** Bundled the project as a downloadable archive (`time_tracker.zip`).
5. **Local Environment Setup (Windows):**
   * Diagnosed missing Python / `PATH` issue in Command Prompt.
   * Installed **Python 3.12.10** via `winget install -e --id Python.Python.3.12`.
   * Verified Python is working in PowerShell and provided PowerShell-compatible commands to navigate to `D:\OnSyte\TimeSheet tracker\time_tracker`, install dependencies, and launch the app.

---

## 7. How to Run (Windows PowerShell)

```powershell
cd "D:\OnSyte\TimeSheet tracker\time_tracker"
python -m pip install -r requirements.txt
python app.py
```

Then open **`http://127.0.0.1:5000`** in your browser.