import csv
import io
import os
import re
import shutil
import sqlite3
from datetime import date, datetime, timedelta
from flask import Flask, jsonify, render_template, request, send_file
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

app = Flask(__name__)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "timesheet.db")
BACKUP_DIR = os.path.join(BASE_DIR, "backups")
os.makedirs(BACKUP_DIR, exist_ok=True)


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()
    cur = conn.cursor()
    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS projects (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            is_default INTEGER NOT NULL DEFAULT 0
        );

        CREATE TABLE IF NOT EXISTS tags (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE IF NOT EXISTS entries (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            project_id INTEGER NOT NULL,
            entry_date TEXT NOT NULL,
            hours REAL NOT NULL,
            tags TEXT DEFAULT '',
            description TEXT DEFAULT '',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (project_id) REFERENCES projects(id)
        );
        """
    )
    conn.commit()
    conn.close()
    auto_backup()


def auto_backup():
    """Creates one automatic daily backup copy in backups/ on startup or changes."""
    if not os.path.exists(DB_PATH):
        return
    today_str = date.today().strftime("%Y-%m-%d")
    backup_file = os.path.join(BACKUP_DIR, f"timesheet_auto_{today_str}.db")
    if not os.path.exists(backup_file):
        shutil.copy2(DB_PATH, backup_file)


def parse_hours(raw_value):
    """Accepts decimal (e.g. '1.5') or HH:MM (e.g. '1:30'). Returns float hours."""
    s = str(raw_value).strip()
    if not s:
        raise ValueError("Hours value is required.")

    if ":" in s:
        match = re.fullmatch(r"(\d+):([0-5]?\d)", s)
        if not match:
            raise ValueError("Invalid HH:MM format. Use e.g. 1:30 or 0:45.")
        h, m = int(match.group(1)), int(match.group(2))
        total = h + (m / 60.0)
    else:
        try:
            total = float(s)
        except ValueError:
            raise ValueError("Invalid hours. Use decimal (1.5) or HH:MM (1:30).")

    if total <= 0:
        raise ValueError("Hours must be greater than 0.")
    return round(total, 4)


def save_tags(conn, tags_str):
    if not tags_str:
        return ""
    cleaned = []
    seen = set()
    for t in tags_str.split(","):
        tag = t.strip()
        if tag and tag.lower() not in seen:
            seen.add(tag.lower())
            cleaned.append(tag)
            conn.execute("INSERT OR IGNORE INTO tags (name) VALUES (?)", (tag,))
    return ", ".join(cleaned)


def build_filtered_query(args):
    query = """
        SELECT e.id, e.project_id, p.name AS project_name, e.entry_date,
               e.hours, e.tags, e.description
        FROM entries e
        JOIN projects p ON p.id = e.project_id
        WHERE 1=1
    """
    params = []

    period = args.get("period", "all")
    today = date.today()
    if period == "weekly":
        start = today - timedelta(days=today.weekday())
        end = start + timedelta(days=6)
        query += " AND e.entry_date BETWEEN ? AND ?"
        params.extend([start.isoformat(), end.isoformat()])
    elif period == "monthly":
        start = today.replace(day=1)
        next_month = (start.replace(day=28) + timedelta(days=4)).replace(day=1)
        end = next_month - timedelta(days=1)
        query += " AND e.entry_date BETWEEN ? AND ?"
        params.extend([start.isoformat(), end.isoformat()])
    elif period == "custom":
        start = args.get("start_date")
        end = args.get("end_date")
        if start:
            query += " AND e.entry_date >= ?"
            params.append(start)
        if end:
            query += " AND e.entry_date <= ?"
            params.append(end)

    project_id = args.get("project_id")
    if project_id and project_id != "all":
        query += " AND e.project_id = ?"
        params.append(project_id)

    tag = args.get("tag", "").strip()
    if tag and tag.lower() != "all":
        query += " AND (',' || lower(replace(e.tags, ', ', ',')) || ',') LIKE ?"
        params.append(f"%,{tag.lower()},%")

    query += " ORDER BY e.entry_date DESC, e.id DESC"
    return query, params


# --- Pages ---
@app.route("/")
def index():
    return render_template("index.html")


# --- Projects API ---
@app.route("/api/projects", methods=["GET", "POST"])
def projects():
    conn = get_db()
    if request.method == "POST":
        data = request.get_json(force=True)
        name = (data.get("name") or "").strip()
        is_default = 1 if data.get("is_default") else 0
        if not name:
            conn.close()
            return jsonify({"error": "Project name is required."}), 400
        try:
            if is_default:
                conn.execute("UPDATE projects SET is_default = 0")
            # If this is the very first project, make it default automatically
            count = conn.execute("SELECT COUNT(*) FROM projects").fetchone()[0]
            if count == 0:
                is_default = 1
            conn.execute(
                "INSERT INTO projects (name, is_default) VALUES (?, ?)",
                (name, is_default),
            )
            conn.commit()
        except sqlite3.IntegrityError:
            conn.close()
            return jsonify({"error": "Project already exists."}), 400
        conn.close()
        return jsonify({"status": "ok"})

    rows = conn.execute(
        "SELECT id, name, is_default FROM projects ORDER BY name ASC"
    ).fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])


@app.route("/api/projects/<int:project_id>/default", methods=["POST"])
def set_default_project(project_id):
    conn = get_db()
    conn.execute("UPDATE projects SET is_default = 0")
    conn.execute("UPDATE projects SET is_default = 1 WHERE id = ?", (project_id,))
    conn.commit()
    conn.close()
    return jsonify({"status": "ok"})


# --- Tags API ---
@app.route("/api/tags", methods=["GET"])
def get_tags():
    conn = get_db()
    rows = conn.execute("SELECT name FROM tags ORDER BY lower(name) ASC").fetchall()
    conn.close()
    return jsonify([r["name"] for r in rows])


# --- Entries API ---
@app.route("/api/entries", methods=["GET", "POST"])
def entries():
    conn = get_db()
    if request.method == "POST":
        data = request.get_json(force=True)
        try:
            hours = parse_hours(data.get("hours", ""))
        except ValueError as e:
            conn.close()
            return jsonify({"error": str(e)}), 400

        project_id = data.get("project_id")
        entry_date = (data.get("entry_date") or "").strip()
        if not project_id or not entry_date:
            conn.close()
            return jsonify({"error": "Project and date are required."}), 400

        tags = save_tags(conn, data.get("tags", ""))
        description = (data.get("description") or "").strip()

        conn.execute(
            """
            INSERT INTO entries (project_id, entry_date, hours, tags, description)
            VALUES (?, ?, ?, ?, ?)
            """,
            (project_id, entry_date, hours, tags, description),
        )
        conn.commit()
        conn.close()
        return jsonify({"status": "ok"})

    query, params = build_filtered_query(request.args)
    rows = conn.execute(query, params).fetchall()
    conn.close()
    items = [dict(r) for r in rows]
    total_hours = round(sum(item["hours"] for item in items), 2)
    return jsonify({"entries": items, "total_hours": total_hours})


@app.route("/api/entries/<int:entry_id>", methods=["PUT", "DELETE"])
def entry_detail(entry_id):
    conn = get_db()
    if request.method == "DELETE":
        conn.execute("DELETE FROM entries WHERE id = ?", (entry_id,))
        conn.commit()
        conn.close()
        return jsonify({"status": "ok"})

    data = request.get_json(force=True)
    try:
        hours = parse_hours(data.get("hours", ""))
    except ValueError as e:
        conn.close()
        return jsonify({"error": str(e)}), 400

    project_id = data.get("project_id")
    entry_date = (data.get("entry_date") or "").strip()
    if not project_id or not entry_date:
        conn.close()
        return jsonify({"error": "Project and date are required."}), 400

    tags = save_tags(conn, data.get("tags", ""))
    description = (data.get("description") or "").strip()

    conn.execute(
        """
        UPDATE entries
        SET project_id = ?, entry_date = ?, hours = ?, tags = ?, description = ?
        WHERE id = ?
        """,
        (project_id, entry_date, hours, tags, description, entry_id),
    )
    conn.commit()
    conn.close()
    return jsonify({"status": "ok"})


# --- Export CSV ---
@app.route("/api/export/csv", methods=["GET"])
def export_csv():
    conn = get_db()
    query, params = build_filtered_query(request.args)
    rows = conn.execute(query, params).fetchall()
    conn.close()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Date", "Project", "Tags", "Description", "Hours"])
    total = 0.0
    for r in rows:
        total += r["hours"]
        writer.writerow([
            r["entry_date"],
            r["project_name"],
            r["tags"],
            r["description"],
            f"{r['hours']:.2f}",
        ])
    writer.writerow([])
    writer.writerow(["", "", "", "Total Hours", f"{total:.2f}"])

    mem = io.BytesIO(output.getvalue().encode("utf-8"))
    mem.seek(0)
    filename = f"timesheet_{date.today().isoformat()}.csv"
    return send_file(mem, mimetype="text/csv", as_attachment=True, download_name=filename)


# --- Export PDF ---
@app.route("/api/export/pdf", methods=["GET"])
def export_pdf():
    conn = get_db()
    query, params = build_filtered_query(request.args)
    rows = conn.execute(query, params).fetchall()
    conn.close()

    freelancer = request.args.get("freelancer", "").strip()
    client = request.args.get("client", "").strip()
    billing_period = request.args.get("billing_period", "").strip()
    notes = request.args.get("notes", "").strip()

    mem = io.BytesIO()
    doc = SimpleDocTemplate(
        mem,
        pagesize=A4,
        leftMargin=16 * mm,
        rightMargin=16 * mm,
        topMargin=16 * mm,
        bottomMargin=16 * mm,
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "TitleStyle",
        parent=styles["Heading1"],
        fontSize=18,
        textColor=colors.HexColor("#1e293b"),
        spaceAfter=6,
    )
    meta_style = ParagraphStyle(
        "MetaStyle",
        parent=styles["Normal"],
        fontSize=10,
        leading=14,
        textColor=colors.HexColor("#334155"),
    )
    cell_style = ParagraphStyle(
        "CellStyle",
        parent=styles["Normal"],
        fontSize=9,
        leading=12,
        textColor=colors.HexColor("#1e293b"),
    )

    story = [Paragraph("TIMESHEET", title_style)]

    meta_lines = []
    if freelancer:
        meta_lines.append(f"<b>From:</b> {freelancer}")
    if client:
        meta_lines.append(f"<b>Client:</b> {client}")
    if billing_period:
        meta_lines.append(f"<b>Billing Period:</b> {billing_period}")
    meta_lines.append(f"<b>Generated On:</b> {date.today().isoformat()}")

    story.append(Paragraph("<br/>".join(meta_lines), meta_style))
    story.append(Spacer(1, 12))

    table_data = [["Date", "Project", "Tags", "Description", "Hours"]]
    total = 0.0
    for r in rows:
        total += r["hours"]
        table_data.append([
            r["entry_date"],
            Paragraph(r["project_name"], cell_style),
            Paragraph(r["tags"] or "-", cell_style),
            Paragraph(r["description"] or "-", cell_style),
            f"{r['hours']:.2f}",
        ])

    table_data.append(["", "", "", Paragraph("<b>Total Hours</b>", cell_style), f"{total:.2f}"])

    col_widths = [24 * mm, 34 * mm, 32 * mm, 68 * mm, 20 * mm]
    table = Table(table_data, colWidths=col_widths, repeatRows=1)
    table.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e293b")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, 0), 9.5),
            ("ALIGN", (4, 0), (4, -1), "RIGHT"),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("GRID", (0, 0), (-1, -2), 0.5, colors.HexColor("#cbd5e1")),
            ("ROWBACKGROUNDS", (0, 1), (-1, -2), [colors.white, colors.HexColor("#f8fafc")]),
            ("TOPPADDING", (0, 0), (-1, -1), 6),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ("BACKGROUND", (0, -1), (-1, -1), colors.HexColor("#e2e8f0")),
            ("FONTNAME", (4, -1), (4, -1), "Helvetica-Bold"),
            ("BOX", (0, -1), (-1, -1), 0.75, colors.HexColor("#94a3b8")),
        ])
    )
    story.append(table)

    if notes:
        story.append(Spacer(1, 14))
        story.append(Paragraph(f"<b>Notes:</b><br/>{notes}", meta_style))

    doc.build(story)
    mem.seek(0)
    filename = f"timesheet_{date.today().isoformat()}.pdf"
    return send_file(mem, mimetype="application/pdf", as_attachment=True, download_name=filename)


# --- Backup & Restore ---
@app.route("/api/backup", methods=["GET"])
def download_backup():
    if not os.path.exists(DB_PATH):
        return jsonify({"error": "Database not found."}), 404
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_copy = os.path.join(BACKUP_DIR, f"timesheet_manual_{timestamp}.db")
    shutil.copy2(DB_PATH, backup_copy)
    return send_file(
        DB_PATH,
        mimetype="application/x-sqlite3",
        as_attachment=True,
        download_name=f"timesheet_backup_{timestamp}.db",
    )


@app.route("/api/restore", methods=["POST"])
def restore_backup():
    file = request.files.get("file")
    if not file or not file.filename.endswith(".db"):
        return jsonify({"error": "Please upload a valid .db backup file."}), 400

    # Safety snapshot before overwriting current DB
    safety_copy = os.path.join(
        BACKUP_DIR, f"timesheet_pre_restore_{datetime.now().strftime('%Y%m%d_%H%M%S')}.db"
    )
    if os.path.exists(DB_PATH):
        shutil.copy2(DB_PATH, safety_copy)

    file.save(DB_PATH)
    return jsonify({"status": "ok"})


if __name__ == "__main__":
    init_db()
    app.run(host="127.0.0.1", port=5000, debug=False)
