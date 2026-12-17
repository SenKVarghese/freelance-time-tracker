# Freelance Time Tracker

A lightweight, offline-capable local web application for logging freelance work hours, managing projects and tags, safeguarding data with automated and manual SQLite backups, and exporting professional CSV and PDF timesheets for billing.

## Features

- **Manual Time Logging:** Log entries with project, date, hours (supports both decimal like `1.5` and `HH:MM` like `1:30`), reusable/free-text tags, and task descriptions.
- **Project Management:** Create projects and set a persistent default project for quick entry.
- **Filtering & Totals:** Filter entries by date range (`Weekly`, `Monthly`, `Custom`, `All Time`), project, and tag with live total hours calculation.
- **Entry Actions:** Edit, copy (pre-fills a new entry with today's date), or delete entries with confirmation.
- **Billing Exports:**
  - **CSV Export:** Exports filtered entries with a Total Hours summary row.
  - **PDF Timesheet Export:** Generates a formatted A4 PDF timesheet via ReportLab with configurable freelancer details, client name, billing period, and notes.
- **Data Safety & Backups:**
  - Local SQLite database (`timesheet.db`) auto-created on first run.
  - Automatic daily backups saved to `backups/timesheet_auto_YYYY-MM-DD.db`.
  - One-click manual database backup download and UI restore (with automatic pre-restore safety snapshot).

## Tech Stack

- **Backend:** Python 3, Flask (`3.0.3`)
- **Database:** SQLite 3
- **PDF Generation:** ReportLab (`4.2.5`)
- **Frontend:** HTML5, CSS3, Vanilla JavaScript (`templates/index.html`)

## Getting Started

### Prerequisites

- Python 3.10+

### Installation

1. Clone the repository:
   ```bash
   git clone https://github.com/SenKVarghese/freelance-time-tracker.git
   cd freelance-time-tracker
   ```

2. Create and activate a virtual environment (recommended):
   ```bash
   python -m venv .venv
   # Windows
   .venv\Scripts\activate
   # macOS/Linux
   source .venv/bin/activate
   ```

3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

4. Run the application:
   ```bash
   python app.py
   ```

5. Open your browser and navigate to `http://127.0.0.1:5000`.

## Project Structure

```text
freelance-time-tracker/
├── app.py                  # Flask server, SQLite logic, API routes, CSV/PDF export, backups
├── requirements.txt        # Python dependencies (Flask, ReportLab)
├── templates/
│   └── index.html          # Single-page frontend UI
├── project-documentation---local-freelance-time-tracker.md
├── LICENSE
└── README.md
```

## License

This project is licensed under the [MIT License](LICENSE).
