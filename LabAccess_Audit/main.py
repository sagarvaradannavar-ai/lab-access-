"""
LabAccess Audit - Computer Lab Accessibility Audit
Educational screening and documentation tool.
Python 3.9+ | Tkinter | SQLite | ReportLab (for PDF export)
"""

import os
import sqlite3
from datetime import date, datetime
import tkinter as tk
from tkinter import ttk, messagebox, filedialog

APP_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(APP_DIR, "labaccess_audit.db")

CHECKLIST = {
    "Physical Accessibility": [
        "Is there a step-free route to the computer laboratory?",
        "Is the laboratory entrance accessible and easy to open?",
        "Are doorways wide enough for wheelchair access?",
        "Are ramps available where level changes exist?",
        "Is a lift available when the laboratory is not on the ground floor?",
        "Are pathways inside the laboratory wide and free from obstacles?",
        "Is there sufficient space for wheelchair turning and movement?",
        "Are workstations accessible to users with different mobility needs?",
        "Are desks and work surfaces at usable heights?",
        "Is suitable seating available for different users?",
        "Are switches and controls reachable?",
        "Are emergency exits and evacuation routes accessible?",
        "Are signs clear, readable and easy to locate?",
    ],
    "Computer and Digital Accessibility": [
        "Can the computer be operated using only a keyboard?",
        "Is keyboard focus visible while navigating?",
        "Are commonly used applications compatible with screen readers?",
        "Can users enlarge text and interface content?",
        "Is screen magnification software available when required?",
        "Is text and background contrast sufficient for readability?",
        "Do images and icons have meaningful text alternatives where needed?",
        "Do videos used for learning provide captions or transcripts?",
        "Are forms and controls clearly labelled?",
        "Are accessible learning documents available?",
        "Are adaptive input devices available when required?",
        "Can users adjust display, audio and input settings?",
        "Are login and authentication steps accessible?",
    ],
    "Environmental Conditions": [
        "Is lighting sufficient throughout the laboratory?",
        "Is screen glare minimized by suitable lighting and placement?",
        "Is the noise level suitable for focused work?",
        "Are temperature and ventilation reasonably comfortable?",
        "Are emergency instructions displayed in an understandable format?",
        "Are staff members aware of basic accessibility support procedures?",
        "Is accessibility equipment maintained and available when needed?",
    ],
}

STATUSES = ["Yes", "No", "Not Applicable", "Not Checked"]


class LabAccessAudit:
    def __init__(self, root):
        self.root = root
        self.root.title("LabAccess Audit - Computer Lab Accessibility Audit")
        self.root.geometry("1120x760")
        self.root.minsize(900, 620)
        self.responses = {}
        self.comments = {}
        self.current_audit_id = None
        self._init_db()
        self.setup_style()
        self._load_audit_list()

    def _init_db(self):
        with sqlite3.connect(DB_PATH) as con:
            con.execute("""
                CREATE TABLE IF NOT EXISTS audits (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    lab_name TEXT NOT NULL,
                    location TEXT,
                    auditor TEXT,
                    audit_date TEXT,
                    observations TEXT,
                    score REAL,
                    created_at TEXT
                )
            """)
            con.execute("""
                CREATE TABLE IF NOT EXISTS audit_items (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    audit_id INTEGER NOT NULL,
                    category TEXT NOT NULL,
                    question TEXT NOT NULL,
                    
                    status TEXT NOT NULL,
                    comment TEXT,
                    FOREIGN KEY(audit_id) REFERENCES audits(id)
                )
            """)
    
    def setup_style(self):
        style = ttk.Style()

        try:
            style.theme_use("clam")
        except tk.TclError:
            pass

        header = ttk.Frame(self.root, padding=12)
        header.pack(fill="x")

        ttk.Label(
            header,
            text="LabAccess Audit",
            font=("Segoe UI", 22, "bold")
        ).pack(anchor="w")

        details = ttk.LabelFrame(self.root, text="Laboratory Details", padding=10)
        details.pack(fill="x", padx=12, pady=6)

        self.lab_var = tk.StringVar()
        self.location_var = tk.StringVar()
        self.auditor_var = tk.StringVar()
        self.date_var = tk.StringVar(value=date.today().isoformat())

        fields = [
            ("Laboratory Name", self.lab_var),
            ("Location / Block", self.location_var),
            ("Auditor Name", self.auditor_var),
            ("Audit Date (YYYY-MM-DD)", self.date_var),
        ]

        for i, (label, var) in enumerate(fields):
            col = i % 2
            row = i // 2
            ttk.Label(details, text=label).grid(
                row=row, column=col*2, sticky="w", padx=5, pady=5
            )
            ttk.Entry(details, textvariable=var, width=42).grid(
                row=row, column=col*2+1, sticky="ew", padx=5, pady=5
            )

        details.columnconfigure(1, weight=1)
        details.columnconfigure(3, weight=1)

        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill="both", expand=True, padx=12, pady=6)

        self.status_vars = {}
        self.comment_vars = {}
        for category, questions in CHECKLIST.items():
            frame = ttk.Frame(self.notebook, padding=10)
            self.notebook.add(frame, text=category)
            canvas = tk.Canvas(frame, highlightthickness=0)
            scrollbar = ttk.Scrollbar(frame, orient="vertical", command=canvas.yview)
            inner = ttk.Frame(canvas)
            inner.bind("<Configure>", lambda e, c=canvas: c.configure(scrollregion=c.bbox("all")))
            canvas.create_window((0, 0), window=inner, anchor="nw")
            canvas.configure(yscrollcommand=scrollbar.set)
            canvas.pack(side="left", fill="both", expand=True)
            scrollbar.pack(side="right", fill="y")

            ttk.Label(inner, text=category, font=("Segoe UI", 13, "bold")).grid(
                row=0, column=0, columnspan=3, sticky="w", pady=(0, 8)
            )
            ttk.Label(inner, text="Checklist item", font=("Segoe UI", 9, "bold")).grid(row=1, column=0, sticky="w")
            ttk.Label(inner, text="Status", font=("Segoe UI", 9, "bold")).grid(row=1, column=1, sticky="w", padx=8)
            ttk.Label(inner, text="Observation / comment", font=("Segoe UI", 9, "bold")).grid(row=1, column=2, sticky="w")
            for idx, question in enumerate(questions, start=2):
                key = (category, question)
                self.status_vars[key] = tk.StringVar(value="Not Checked")
                self.comment_vars[key] = tk.StringVar()
                ttk.Label(inner, text=question, wraplength=510).grid(row=idx, column=0, sticky="w", pady=5, padx=(0, 8))
                combo = ttk.Combobox(inner, textvariable=self.status_vars[key], values=STATUSES,
                                     state="readonly", width=17)
                combo.grid(row=idx, column=1, sticky="w", padx=8, pady=4)
                ttk.Entry(inner, textvariable=self.comment_vars[key], width=42).grid(
                    row=idx, column=2, sticky="ew", padx=5, pady=4
                )
            inner.columnconfigure(0, weight=2)
            inner.columnconfigure(2, weight=1)

        bottom = ttk.Frame(self.root, padding=(12, 5))
        bottom.pack(fill="x")
        ttk.Button(bottom, text="Calculate Score", command=self.show_score).pack(side="left", padx=4)
        ttk.Button(bottom, text="Save Audit", command=self.save_audit).pack(side="left", padx=4)
        ttk.Button(bottom, text="Export PDF", command=self.export_pdf).pack(side="left", padx=4)
        ttk.Button(bottom, text="Clear Form", command=self.clear_form).pack(side="left", padx=4)
        ttk.Button(bottom, text="View Saved Audits", command=self.show_saved).pack(side="left", padx=4)
        self.score_label = ttk.Label(bottom, text="Indicative score: Not calculated", font=("Segoe UI", 10, "bold"))
        self.score_label.pack(side="right", padx=6)

        note = ttk.Label(
            self.root,
            text="Note: This is an educational screening tool, not a statutory accessibility certification.",
            foreground="#8a4b08"
        )
        note.pack(anchor="w", padx=16, pady=(0, 8))

    def _get_results(self):
        results = []
        for category, questions in CHECKLIST.items():
            for question in questions:
                key = (category, question)
                results.append({
                    "category": category,
                    "question": question,
                    "status": self.status_vars[key].get(),
                    "comment": self.comment_vars[key].get().strip()
                })
        return results

    def _score(self):
        results = self._get_results()
        yes_count = sum(1 for x in results if x["status"] == "Yes")
        applicable = sum(1 for x in results if x["status"] in ("Yes", "No"))
        score = (yes_count / applicable * 100) if applicable else 0.0
        return score, yes_count, applicable

    def show_score(self):
        score, yes_count, applicable = self._score()
        self.score_label.config(text=f"Indicative score: {score:.1f}% ({yes_count}/{applicable})")
        messagebox.showinfo(
            "Checklist Score",
            f"Indicative score: {score:.1f}%\nYes responses: {yes_count}\nApplicable checked items: {applicable}\n\n"
            "Not Applicable and Not Checked items are excluded. This project-defined score is not a legal compliance rating."
        )

    def _validate(self):
        if not self.lab_var.get().strip():
            messagebox.showwarning("Missing information", "Please enter the laboratory name.")
            return False
        if not self.date_var.get().strip():
            messagebox.showwarning("Missing information", "Please enter the audit date.")
            return False
        try:
            datetime.strptime(self.date_var.get().strip(), "%Y-%m-%d")
        except ValueError:
            messagebox.showwarning("Invalid date", "Enter the date in YYYY-MM-DD format.")
            return False
        return True

    def save_audit(self):
             if not self._validate():
                 return
             score, _, _ = self._score()
             observations = ""
             results = self._get_results()
             with sqlite3.connect(DB_PATH) as con:
               cur = con.cursor()
               cur.execute("""
                INSERT INTO audits (lab_name, location, auditor, audit_date, observations, score, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                self.lab_var.get().strip(), self.location_var.get().strip(),
                self.auditor_var.get().strip(), self.date_var.get().strip(),
                observations, score, datetime.now().isoformat(timespec="seconds")
            ))
               audit_id = cur.lastrowid
               cur.executemany("""
                INSERT INTO audit_items (audit_id, category, question, status, comment)
                VALUES (?, ?, ?, ?, ?)
            """, [
                (audit_id, x["category"], x["question"], x["status"], x["comment"])
                for x in results
            ])
               self.current_audit_id = audit_id
             self.score_label.config(text=f"Indicative score: {score:.1f}%")
             self._load_audit_list()
             messagebox.showinfo(
            "Saved",
            f"Audit saved successfully.\nAudit ID: {audit_id}\nDatabase: {DB_PATH}"
        )

    def _load_audit_list(self):
        # Refresh saved audit data when the saved-audits window is opened.
        self.saved_rows = []
        with sqlite3.connect(DB_PATH) as con:
            self.saved_rows = con.execute(
                "SELECT id, lab_name, audit_date, score FROM audits ORDER BY id DESC"
            ).fetchall()

    def show_saved(self):
        self._load_audit_list()
        win = tk.Toplevel(self.root)
        win.title("Saved Audit Records")
        win.geometry("720x420")
        ttk.Label(win, text="Previously Saved Audits", font=("Segoe UI", 15, "bold")).pack(anchor="w", padx=12, pady=10)
        columns = ("id", "lab", "date", "score")
        tree = ttk.Treeview(win, columns=columns, show="headings")
        for col, title, width in [
            ("id", "Audit ID", 80), ("lab", "Laboratory", 260),
            ("date", "Audit Date", 140), ("score", "Score (%)", 120)
        ]:
            tree.heading(col, text=title)
            tree.column(col, width=width, anchor="center" if col != "lab" else "w")
        tree.pack(fill="both", expand=True, padx=12, pady=8)
        for row in self.saved_rows:
            tree.insert("", "end", values=(row[0], row[1], row[2], f"{row[3]:.1f}"))
        ttk.Label(win, text="Records are stored locally in labaccess_audit.db.").pack(anchor="w", padx=12, pady=5)

    def clear_form(self):
        if not messagebox.askyesno("Clear form", "Clear all entered details and checklist responses? Unsaved changes will be lost."):
            return
        self.lab_var.set("")
        self.location_var.set("")
        self.auditor_var.set("")
        self.date_var.set(date.today().isoformat())
        for key in self.status_vars:
            self.status_vars[key].set("Not Checked")
            self.comment_vars[key].set("")
        
    def export_pdf(self):
        if not self._validate():
            return

        try:
            from reportlab.lib import colors
            from reportlab.lib.pagesizes import A4
            from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
            from reportlab.lib.units import mm
            from reportlab.platypus import (
                SimpleDocTemplate,
                Paragraph,
                Spacer,
                Table,
                TableStyle,
                KeepTogether
            )
            from reportlab.lib.enums import TA_CENTER

        except ImportError:
            messagebox.showerror(
                "ReportLab not installed",
                "PDF export requires ReportLab.\n"
                "Open PowerShell in the project folder and run:\n"
                "py -m pip install reportlab"
            )
            return

        default_name = f"LabAccess_Audit_{self.date_var.get()}.pdf"

        
        return
        default_name = f"LabAccess_Audit_{self.date_var.get()}.pdf"
        path = filedialog.asksaveasfilename(
            defaultextension=".pdf", initialfile=default_name,
            filetypes=[("PDF files", "*.pdf")]
        )
        if not path:
            return

        score, yes_count, applicable = self._score()
        styles = getSampleStyleSheet()
        styles.add(ParagraphStyle(name="ReportTitle", parent=styles["Title"], alignment=TA_CENTER, fontSize=17, leading=21))
        styles.add(ParagraphStyle(name="SmallCell", parent=styles["BodyText"], fontSize=7.5, leading=9))
        story = [
            Paragraph("LabAccess Audit", styles["ReportTitle"]),
            Paragraph("Computer Laboratory Accessibility Audit Report", styles["Heading2"]),
            Spacer(1, 5*mm),
            Paragraph(f"<b>Laboratory:</b> {self.lab_var.get().strip()}", styles["BodyText"]),
            Paragraph(f"<b>Location / Block:</b> {self.location_var.get().strip() or 'Not provided'}", styles["BodyText"]),
            Paragraph(f"<b>Auditor:</b> {self.auditor_var.get().strip() or 'Not provided'}", styles["BodyText"]),
            Paragraph(f"<b>Audit date:</b> {self.date_var.get().strip()}", styles["BodyText"]),
            Spacer(1, 4*mm),
            Paragraph(f"<b>Indicative checklist score:</b> {score:.1f}% ({yes_count} Yes responses out of {applicable} applicable checked items)", styles["BodyText"]),
            Spacer(1, 3*mm),
            Paragraph("Checklist Results", styles["Heading2"]),
        ]

        current_category = None
        for item in self._get_results():
            if item["category"] != current_category:
                current_category = item["category"]
                story.append(Paragraph(current_category, styles["Heading3"]))
            data = [[
                Paragraph("<b>Checklist item</b>", styles["SmallCell"]),
                Paragraph("<b>Status</b>", styles["SmallCell"]),
                Paragraph("<b>Observation / comment</b>", styles["SmallCell"])
            ], [
                Paragraph(item["question"].replace("&", "&amp;"), styles["SmallCell"]),
                Paragraph(item["status"], styles["SmallCell"]),
                Paragraph((item["comment"] or "—").replace("&", "&amp;"), styles["SmallCell"])
            ]]
            table = Table(data, colWidths=[105*mm, 27*mm, 48*mm], repeatRows=1)
            table.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e8eef5")),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 4),
                ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]))
            story.extend([table, Spacer(1, 2*mm)])

            story.extend([
            Spacer(1, 4*mm),
            Paragraph("Interpretation and Important Note", styles["Heading2"]),
            Paragraph(
                "This report is generated by an educational screening and documentation application. "
                "The score is project-defined and is not a statutory accessibility rating or legal compliance certificate. "
                "Not Applicable and Not Checked responses are excluded from the score. "
                "Institutions should consult applicable Indian accessibility standards, qualified professionals "
                "and persons with disabilities before making formal compliance decisions.",
                styles["BodyText"]
            ),
            Spacer(1, 5*mm),
            Paragraph(f"Generated on: {datetime.now().strftime('%Y-%m-%d %H:%M')}", styles["Italic"])
        ])
        try:
            doc = SimpleDocTemplate(path, pagesize=A4, rightMargin=15*mm, leftMargin=15*mm,
                                    topMargin=15*mm, bottomMargin=15*mm)
            doc.build(story)
            messagebox.showinfo("PDF created", f"PDF report saved successfully:\n{path}")
        except Exception as exc:
            messagebox.showerror("PDF export failed", f"Could not create the PDF:\n{exc}")


if __name__ == "__main__":
    root = tk.Tk()
    app = LabAccessAudit(root)
    root.mainloop()
