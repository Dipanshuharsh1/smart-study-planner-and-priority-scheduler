"""
Student Study Planner - single file (Tkinter GUI)
Run:  python study_planner.py
Saves your tasks in tasks.csv next to this file.
"""

import csv
import os
import tkinter as tk
from datetime import date, datetime, timedelta
from tkinter import font as tkfont
from tkinter import messagebox, ttk

# ---------- data and priority logic ----------
FIELDS = ["subject", "task", "deadline", "difficulty", "hours", "status"]
DAY_NAMES = ["Monday", "Tuesday", "Wednesday", "Thursday",
             "Friday", "Saturday", "Sunday"]
FILE_NAME = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                         "tasks.csv")

def load_tasks():
    tasks = []
    if not os.path.exists(FILE_NAME):
        return tasks
    try:
        with open(FILE_NAME, newline="", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                try:
                    datetime.strptime(row["deadline"], "%Y-%m-%d")
                    tasks.append({
                        "subject": row["subject"].strip(),
                        "task": row["task"].strip(),
                        "deadline": row["deadline"],
                        "difficulty": int(row["difficulty"]),
                        "hours": int(row["hours"]),
                        "status": row["status"].strip().capitalize(),
                    })
                except (KeyError, ValueError, AttributeError):
                    print("Skipped a bad row in the CSV file.")
    except OSError as err:
        print("Could not read file:", err)
    return tasks


def save_tasks(tasks):
    try:
        with open(FILE_NAME, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=FIELDS)
            writer.writeheader()
            writer.writerows(tasks)
    except OSError as err:
        print("Could not save file:", err)


def fmt_hours(h):
    return str(int(h)) if float(h).is_integer() else f"{h:.1f}"


def days_left(task):
    d = datetime.strptime(task["deadline"], "%Y-%m-%d").date()
    return (d - date.today()).days


def urgency(days):
    if days <= 1:
        return 10
    if days <= 3:
        return 7
    if days <= 7:
        return 4
    return 1


def priority_score(task):
    return (urgency(days_left(task)) * 2
            + task["difficulty"] * 1.5
            + task["hours"] * 0.5)


def pending(tasks):
    return [t for t in tasks if t["status"] == "Pending"]


def ranked(tasks):
    return sorted(pending(tasks), key=lambda t: (-priority_score(t), t["deadline"]))


# ---------- colours ----------
BG = "#f7f7f8"
CARD = "#ffffff"
TEXT = "#1f2328"
MUTED = "#6b7280"
BORDER = "#e5e7eb"
ACCENT = "#4f46e5"
ACCENT_DARK = "#4338ca"
SELECT = "#e0e7ff"
RED = "#dc2626"
ORANGE = "#d97706"
GREEN = "#16a34a"


# ---------- small helpers (no GUI) ----------
def parse_date(text):
    return datetime.strptime(text, "%Y-%m-%d").date()


def days_text(task):
    if task["status"] == "Completed":
        return "-"
    left = days_left(task)
    if left < 0:
        return "Overdue"
    if left == 0:
        return "Today"
    return str(left)


def due_tag(task):
    if task["status"] == "Completed":
        return "done"
    left = days_left(task)
    if left < 0:
        return "overdue"
    if left <= 1:
        return "soon"
    return ""


def due_phrase(task):
    left = days_left(task)
    if left < 0:
        return "overdue"
    if left == 0:
        return "today"
    if left == 1:
        return "tomorrow"
    return f"in {left} days"


def hours_between(start, end, by_day):
    total, d = 0.0, start
    while d <= end:
        total += by_day.get(d.weekday(), 0)
        d += timedelta(days=1)
    return total


def build_schedule(tasks, by_day):
    """Return ([(date, [(name, hours)])], [(task, hours_left)])."""
    items = ranked(tasks)
    if not items or sum(by_day.values()) == 0:
        return [], []
    remaining = {id(t): float(t["hours"]) for t in items}
    today = date.today()
    last = max(parse_date(t["deadline"]) for t in items)
    horizon = min(max(last, today + timedelta(days=6)),
                  today + timedelta(days=60))
    days, day = [], today
    while day <= horizon and any(v > 0 for v in remaining.values()):
        free = by_day.get(day.weekday(), 0)
        lines = []
        for t in items:
            deadline = parse_date(t["deadline"])
            if remaining[id(t)] <= 0 or free <= 0:
                continue
            if day > deadline and deadline >= today:
                continue
            spend = min(remaining[id(t)], free)
            remaining[id(t)] -= spend
            free -= spend
            lines.append((f"{t['subject']} - {t['task']}", spend))
        if lines:
            days.append((day, lines))
        day += timedelta(days=1)
    leftover = [(t, remaining[id(t)]) for t in items if remaining[id(t)] > 0]
    return days, leftover


def find_conflicts(tasks, by_day):
    items = pending(tasks)
    today = date.today()
    messages = []
    for t in items:
        if days_left(t) < 0:
            messages.append(f"Overdue: {t['subject']} - {t['task']} "
                            f"(was due {t['deadline']})")
    for deadline in sorted({t["deadline"] for t in items}):
        d = parse_date(deadline)
        if d < today:
            continue
        required = sum(t["hours"] for t in items if t["deadline"] <= deadline)
        available = hours_between(today, d, by_day)
        if required > available:
            messages.append(
                f"Not enough time before {deadline}: need "
                f"{fmt_hours(required)} h, have "
                f"{fmt_hours(available)} h "
                f"(short by {fmt_hours(required - available)} h)")
    return messages


# ---------- add / edit dialog ----------
class TaskDialog(tk.Toplevel):
    def __init__(self, parent, task=None):
        super().__init__(parent, bg=BG)
        self.result = None
        self.old_deadline = task["deadline"] if task else None
        self.title("Edit task" if task else "Add task")
        self.resizable(False, False)
        self.transient(parent)

        default_deadline = (date.today() + timedelta(days=7)).isoformat()
        self.vars = {
            "subject": tk.StringVar(value=task["subject"] if task else ""),
            "task": tk.StringVar(value=task["task"] if task else ""),
            "deadline": tk.StringVar(
                value=task["deadline"] if task else default_deadline),
            "difficulty": tk.StringVar(
                value=str(task["difficulty"]) if task else "3"),
            "hours": tk.StringVar(value=str(task["hours"]) if task else "2"),
        }

        body = ttk.Frame(self, padding=24)
        body.pack()
        rows = [("Subject", "subject", 0, 0),
                ("Task", "task", 0, 0),
                ("Deadline (YYYY-MM-DD)", "deadline", 0, 0),
                ("Difficulty (1-5)", "difficulty", 1, 5),
                ("Estimated hours (1-20)", "hours", 1, 20)]
        first = None
        for i, (label, key, low, high) in enumerate(rows):
            ttk.Label(body, text=label, style="Muted.TLabel").grid(
                row=i * 2, column=0, sticky="w", pady=(10 if i else 0, 3))
            if high:
                widget = ttk.Spinbox(body, from_=low, to=high, width=8,
                                     textvariable=self.vars[key])
                widget.grid(row=i * 2 + 1, column=0, sticky="w")
            else:
                widget = ttk.Entry(body, width=36, textvariable=self.vars[key])
                widget.grid(row=i * 2 + 1, column=0, sticky="we")
            first = first or widget

        self.error = tk.StringVar()
        ttk.Label(body, textvariable=self.error, style="Error.TLabel",
                  wraplength=320).grid(row=10, column=0, sticky="w",
                                       pady=(12, 0))
        buttons = ttk.Frame(body)
        buttons.grid(row=11, column=0, sticky="e", pady=(14, 0))
        ttk.Button(buttons, text="Cancel", command=self.destroy).pack(
            side="left", padx=(0, 8))
        ttk.Button(buttons, text="Save", style="Accent.TButton",
                   command=self.save).pack(side="left")

        self.bind("<Return>", lambda e: self.save())
        self.bind("<Escape>", lambda e: self.destroy())

        self.update_idletasks()
        x = parent.winfo_rootx() + (parent.winfo_width() - self.winfo_width()) // 2
        y = parent.winfo_rooty() + (parent.winfo_height() - self.winfo_height()) // 3
        self.geometry(f"+{max(x, 0)}+{max(y, 0)}")
        first.focus_set()
        try:
            self.wait_visibility()
            self.grab_set()
        except tk.TclError:
            pass
        self.wait_window()

    def save(self):
        subject = self.vars["subject"].get().strip()
        name = self.vars["task"].get().strip()
        if not subject:
            self.error.set("Please enter a subject.")
            return
        if not name:
            self.error.set("Please enter a task name.")
            return
        deadline_text = self.vars["deadline"].get().strip()
        try:
            deadline = parse_date(deadline_text)
        except ValueError:
            self.error.set("Please use the format YYYY-MM-DD, "
                           "for example 2026-10-15.")
            return
        if deadline < date.today() and deadline_text != self.old_deadline:
            self.error.set("The deadline cannot be in the past.")
            return
        try:
            difficulty = int(self.vars["difficulty"].get())
            if not 1 <= difficulty <= 5:
                raise ValueError
        except ValueError:
            self.error.set("Please enter a difficulty between 1 and 5.")
            return
        try:
            hours = int(self.vars["hours"].get())
            if not 1 <= hours <= 20:
                raise ValueError
        except ValueError:
            self.error.set("Please enter hours between 1 and 20.")
            return
        self.result = {"subject": subject, "task": name,
                       "deadline": deadline.isoformat(),
                       "difficulty": difficulty, "hours": hours}
        self.destroy()


# ---------- main window ----------
class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Study Planner")
        self.geometry("960x660")
        self.minsize(800, 560)
        self.configure(bg=BG)

        self.tasks = load_tasks()
        self.free_hours = {
            i: tk.StringVar(value="4" if i >= 5 else "3") for i in range(7)}

        self.setup_style()
        self.build_header()
        self.build_tabs()
        for var in self.free_hours.values():
            var.trace_add("write", lambda *_: self.update_schedule())

        self.bind("<Control-n>", lambda e: self.add_task())
        self.protocol("WM_DELETE_WINDOW", self.on_close)
        self.refresh()

    # ----- style -----
    def setup_style(self):
        families = set(tkfont.families())
        family = next((f for f in ("Segoe UI", "SF Pro Text", "Helvetica Neue",
                                   "Inter", "Ubuntu", "DejaVu Sans")
                       if f in families), "Helvetica")
        self.f = (family, 10)
        self.f_bold = (family, 10, "bold")
        self.f_small = (family, 9)
        self.f_title = (family, 20, "bold")
        self.f_big = (family, 24, "bold")
        self.f_focus = (family, 13, "bold")

        s = ttk.Style(self)
        s.theme_use("clam")
        s.configure(".", background=BG, foreground=TEXT, font=self.f,
                    bordercolor=BORDER, focuscolor=BG)
        s.configure("TFrame", background=BG)
        s.configure("Card.TFrame", background=CARD, relief="solid",
                    borderwidth=1, bordercolor=BORDER, lightcolor=BORDER,
                    darkcolor=BORDER)

        s.configure("TLabel", background=BG, foreground=TEXT)
        s.configure("Title.TLabel", font=self.f_title)
        s.configure("Muted.TLabel", foreground=MUTED, font=self.f_small)
        s.configure("Error.TLabel", foreground=RED)
        s.configure("Focus.TLabel", font=self.f_focus, foreground=ACCENT)
        s.configure("Card.TLabel", background=CARD)
        s.configure("CardBold.TLabel", background=CARD, font=self.f_bold)
        s.configure("CardMuted.TLabel", background=CARD, foreground=MUTED,
                    font=self.f_small)
        s.configure("Big.TLabel", background=CARD, font=self.f_big)

        s.configure("TButton", padding=(14, 7), relief="flat",
                    background="#eceef1", foreground=TEXT, borderwidth=0)
        s.map("TButton", background=[("active", "#e0e3e8")])
        s.configure("Accent.TButton", background=ACCENT, foreground="white")
        s.map("Accent.TButton", background=[("active", ACCENT_DARK)])

        s.configure("TNotebook", background=BG, borderwidth=0,
                    tabmargins=(0, 0, 0, 0))
        s.configure("TNotebook.Tab", padding=(18, 9), background=BG,
                    foreground=MUTED, borderwidth=0, font=self.f_bold)
        s.map("TNotebook.Tab", foreground=[("selected", ACCENT)],
              background=[("selected", BG), ("active", BG)])

        s.layout("Treeview", [("Treeview.treearea", {"sticky": "nswe"})])
        s.configure("Treeview", background=CARD, fieldbackground=CARD,
                    foreground=TEXT, rowheight=32, borderwidth=0,
                    font=self.f)
        s.map("Treeview", background=[("selected", SELECT)],
              foreground=[("selected", TEXT)])
        s.configure("Treeview.Heading", background=BG, foreground=MUTED,
                    font=self.f_bold, relief="flat", padding=(8, 8))
        s.map("Treeview.Heading", background=[("active", BG)])

        s.configure("TEntry", fieldbackground=CARD, padding=6,
                    lightcolor=BORDER, darkcolor=BORDER)
        s.configure("TSpinbox", fieldbackground=CARD, padding=5,
                    lightcolor=BORDER, darkcolor=BORDER, arrowsize=14)
        s.configure("Accent.Horizontal.TProgressbar", troughcolor=BORDER,
                    background=ACCENT, borderwidth=0, thickness=8,
                    lightcolor=ACCENT, darkcolor=ACCENT)

    # ----- layout -----
    def build_header(self):
        head = ttk.Frame(self, padding=(24, 20, 24, 0))
        head.pack(fill="x")
        ttk.Label(head, text="Study Planner", style="Title.TLabel").pack(
            anchor="w")
        self.subtitle = ttk.Label(head, text="", style="Muted.TLabel")
        self.subtitle.pack(anchor="w", pady=(2, 0))

    def build_tabs(self):
        self.nb = ttk.Notebook(self)
        self.nb.pack(fill="both", expand=True, padx=24, pady=(10, 20))
        self.build_tasks_tab()
        self.build_rank_tab()
        self.build_schedule_tab()
        self.build_report_tab()

    def make_tree(self, parent, columns, **kwargs):
        """Tree with a scrollbar inside a card frame."""
        card = ttk.Frame(parent, style="Card.TFrame")
        tree = ttk.Treeview(card, columns=[c[0] for c in columns],
                            selectmode="browse", **kwargs)
        for key, title, width, anchor in columns:
            tree.heading(key, text=title, anchor=anchor)
            tree.column(key, width=width, anchor=anchor, stretch=False)
        bar = ttk.Scrollbar(card, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=bar.set)
        bar.pack(side="right", fill="y")
        tree.pack(side="left", fill="both", expand=True, padx=1, pady=1)
        tree.tag_configure("done", foreground=MUTED)
        tree.tag_configure("overdue", foreground=RED)
        tree.tag_configure("soon", foreground=ORANGE)
        return card, tree

    def build_tasks_tab(self):
        tab = ttk.Frame(self.nb, padding=(0, 14, 0, 0))
        self.nb.add(tab, text="Tasks")

        bar = ttk.Frame(tab)
        bar.pack(fill="x", pady=(0, 10))
        ttk.Button(bar, text="+ Add task", style="Accent.TButton",
                   command=self.add_task).pack(side="left")
        for text, cmd in (("Edit", self.edit_task),
                          ("Done / Undo", self.toggle_done),
                          ("Delete", self.delete_task)):
            ttk.Button(bar, text=text, command=cmd).pack(side="left",
                                                         padx=(8, 0))

        cols = [("subject", "Subject", 150, "w"),
                ("task", "Task", 240, "w"),
                ("deadline", "Deadline", 110, "w"),
                ("diff", "Difficulty", 95, "center"),
                ("hours", "Hours", 60, "center"),
                ("days", "Days left", 80, "center"),
                ("status", "Status", 100, "w")]
        card, self.tree = self.make_tree(tab, cols, show="headings")
        self.tree.column("task", stretch=True)
        card.pack(fill="both", expand=True)
        self.tree.bind("<Double-1>", lambda e: self.edit_task())
        self.tree.bind("<Delete>", lambda e: self.delete_task())
        self.empty_label = ttk.Label(
            card, text="No tasks yet.\nClick  + Add task  to start.",
            style="CardMuted.TLabel", justify="center")

    def build_rank_tab(self):
        tab = ttk.Frame(self.nb, padding=(0, 14, 0, 0))
        self.nb.add(tab, text="Ranking")
        self.focus_label = ttk.Label(tab, text="", style="Focus.TLabel")
        self.focus_label.pack(anchor="w", pady=(0, 10))
        cols = [("rank", "#", 50, "center"),
                ("subject", "Subject", 150, "w"),
                ("task", "Task", 240, "w"),
                ("deadline", "Deadline", 110, "w"),
                ("days", "Days left", 80, "center"),
                ("score", "Score", 80, "center")]
        card, self.rank_tree = self.make_tree(tab, cols, show="headings")
        self.rank_tree.column("task", stretch=True)
        card.pack(fill="both", expand=True)

    def build_schedule_tab(self):
        tab = ttk.Frame(self.nb, padding=(0, 14, 0, 0))
        self.nb.add(tab, text="Schedule")
        tab.columnconfigure(1, weight=1)
        tab.rowconfigure(0, weight=1)

        left = ttk.Frame(tab, style="Card.TFrame", padding=16)
        left.grid(row=0, column=0, sticky="ns", padx=(0, 12))
        ttk.Label(left, text="Free study hours", style="CardBold.TLabel").grid(
            row=0, column=0, columnspan=2, sticky="w", pady=(0, 10))
        for i, name in enumerate(DAY_NAMES):
            ttk.Label(left, text=name, style="Card.TLabel").grid(
                row=i + 1, column=0, sticky="w", pady=4, padx=(0, 16))
            ttk.Spinbox(left, from_=0, to=24, increment=0.5, width=5,
                        textvariable=self.free_hours[i]).grid(
                row=i + 1, column=1, pady=4)
        ttk.Label(left, text="Plan updates as you type.",
                  style="CardMuted.TLabel").grid(
            row=8, column=0, columnspan=2, sticky="w", pady=(10, 0))

        right = ttk.Frame(tab, style="Card.TFrame")
        right.grid(row=0, column=1, sticky="nsew")
        self.sched_tree = ttk.Treeview(right, columns=("hours",),
                                       show="tree headings",
                                       selectmode="none")
        self.sched_tree.heading("#0", text="Plan", anchor="w")
        self.sched_tree.heading("hours", text="Hours", anchor="center")
        self.sched_tree.column("#0", stretch=True)
        self.sched_tree.column("hours", width=80, anchor="center",
                               stretch=False)
        bar = ttk.Scrollbar(right, orient="vertical",
                            command=self.sched_tree.yview)
        self.sched_tree.configure(yscrollcommand=bar.set)
        bar.pack(side="right", fill="y")
        self.sched_tree.pack(side="left", fill="both", expand=True,
                             padx=1, pady=1)
        self.sched_tree.tag_configure("day", font=self.f_bold)
        self.sched_tree.tag_configure("warn", foreground=RED,
                                      font=self.f_bold)

        warn = ttk.Frame(tab, style="Card.TFrame", padding=14)
        warn.grid(row=1, column=0, columnspan=2, sticky="we", pady=(12, 0))
        ttk.Label(warn, text="Deadline check", style="CardBold.TLabel").pack(
            anchor="w")
        self.warn_label = ttk.Label(warn, text="", style="Card.TLabel",
                                    wraplength=800, justify="left")
        self.warn_label.pack(anchor="w", pady=(4, 0))

    def build_report_tab(self):
        tab = ttk.Frame(self.nb, padding=(0, 14, 0, 0))
        self.nb.add(tab, text="Report")
        cards = ttk.Frame(tab)
        cards.pack(fill="x")
        self.stat = {}
        for i, (key, caption) in enumerate((("total", "Total tasks"),
                                            ("done", "Completed"),
                                            ("pending", "Pending"),
                                            ("left", "Hours left"))):
            cards.columnconfigure(i, weight=1, uniform="stat")
            card = ttk.Frame(cards, style="Card.TFrame", padding=16)
            card.grid(row=0, column=i, sticky="we",
                      padx=(0 if i == 0 else 6, 0 if i == 3 else 6))
            self.stat[key] = ttk.Label(card, text="0", style="Big.TLabel")
            self.stat[key].pack(anchor="w")
            ttk.Label(card, text=caption, style="CardMuted.TLabel").pack(
                anchor="w")

        box = ttk.Frame(tab, style="Card.TFrame", padding=16)
        box.pack(fill="both", expand=True, pady=(12, 0))
        ttk.Label(box, text="Hours by subject", style="CardBold.TLabel").pack(
            anchor="w", pady=(0, 8))
        self.subject_box = ttk.Frame(box, style="Card.TFrame")
        self.subject_box.pack(fill="x")
        self.subject_box.columnconfigure(1, weight=1)

    # ----- refresh -----
    def refresh(self):
        self.refresh_header()
        self.refresh_tasks()
        self.refresh_ranking()
        self.refresh_report()
        self.update_schedule()

    def refresh_header(self):
        items = pending(self.tasks)
        if not items:
            self.subtitle.configure(text="All clear. No pending tasks.")
            return
        nxt = min(items, key=lambda t: t["deadline"])
        self.subtitle.configure(
            text=f"{len(items)} pending  ·  next due: {nxt['subject']} - "
                 f"{nxt['task']} ({due_phrase(nxt)})")

    def refresh_tasks(self):
        keep = self.tree.selection()
        self.tree.delete(*self.tree.get_children())
        for i, t in enumerate(self.tasks):
            tag = due_tag(t)
            self.tree.insert("", "end", iid=str(i),
                             values=(t["subject"], t["task"], t["deadline"],
                                     t["difficulty"], t["hours"],
                                     days_text(t), t["status"]),
                             tags=(tag,) if tag else ())
        if keep and self.tree.exists(keep[0]):
            self.tree.selection_set(keep[0])
        if self.tasks:
            self.empty_label.place_forget()
        else:
            self.empty_label.place(relx=0.5, rely=0.45, anchor="center")

    def refresh_ranking(self):
        self.rank_tree.delete(*self.rank_tree.get_children())
        items = ranked(self.tasks)
        for n, t in enumerate(items, 1):
            tag = due_tag(t)
            self.rank_tree.insert(
                "", "end",
                values=(n, t["subject"], t["task"], t["deadline"],
                        days_text(t), f"{priority_score(t):g}"),
                tags=(tag,) if tag else ())
        if items:
            self.focus_label.configure(
                text=f"Focus first:  {items[0]['subject']} - "
                     f"{items[0]['task']}")
        else:
            self.focus_label.configure(text="Nothing pending. Nice work!")

    def refresh_report(self):
        done = [t for t in self.tasks if t["status"] == "Completed"]
        total_h = sum(t["hours"] for t in self.tasks)
        done_h = sum(t["hours"] for t in done)
        self.stat["total"].configure(text=str(len(self.tasks)))
        self.stat["done"].configure(text=str(len(done)))
        self.stat["pending"].configure(text=str(len(self.tasks) - len(done)))
        self.stat["left"].configure(text=str(total_h - done_h))

        for child in self.subject_box.winfo_children():
            child.destroy()
        by_subject = {}
        for t in self.tasks:
            by_subject[t["subject"]] = by_subject.get(t["subject"], 0) + t["hours"]
        if not by_subject:
            ttk.Label(self.subject_box, text="No data yet.",
                      style="CardMuted.TLabel").grid(row=0, column=0)
            return
        top = max(by_subject.values())
        for r, (subject, hours) in enumerate(sorted(by_subject.items())):
            ttk.Label(self.subject_box, text=subject, width=18,
                      style="Card.TLabel").grid(row=r, column=0, sticky="w",
                                                pady=5)
            ttk.Progressbar(self.subject_box, maximum=top, value=hours,
                            style="Accent.Horizontal.TProgressbar").grid(
                row=r, column=1, sticky="we", padx=12)
            ttk.Label(self.subject_box, text=f"{hours} h",
                      style="Card.TLabel").grid(row=r, column=2, sticky="e")

    def read_free_hours(self):
        by_day = {}
        for i, var in self.free_hours.items():
            try:
                value = float(var.get())
            except ValueError:
                return None
            by_day[i] = min(max(value, 0), 24)
        return by_day

    def update_schedule(self):
        by_day = self.read_free_hours()
        if by_day is None:
            return
        tree = self.sched_tree
        tree.delete(*tree.get_children())
        days, leftover = build_schedule(self.tasks, by_day)
        for day, lines in days:
            total = sum(h for _, h in lines)
            parent = tree.insert(
                "", "end", open=True, tags=("day",),
                text=f"{DAY_NAMES[day.weekday()]}  ·  {day.strftime('%d %b')}",
                values=(fmt_hours(total),))
            for name, hours in lines:
                tree.insert(parent, "end", text="     " + name,
                            values=(fmt_hours(hours),))
        if leftover:
            parent = tree.insert("", "end", open=True, tags=("warn",),
                                 text="Not fully scheduled", values=("",))
            for t, hours in leftover:
                tree.insert(parent, "end",
                            text=f"     {t['subject']} - {t['task']}",
                            values=(fmt_hours(hours),))

        if not pending(self.tasks):
            self.warn_label.configure(text="No pending tasks.",
                                      foreground=MUTED)
            return
        messages = find_conflicts(self.tasks, by_day)
        if messages:
            self.warn_label.configure(text="\n".join(messages),
                                      foreground=RED)
        else:
            self.warn_label.configure(
                text="You have enough time for every deadline.",
                foreground=GREEN)

    # ----- actions -----
    def save(self):
        save_tasks(self.tasks)
        self.refresh()

    def selected_task(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showinfo("Select a task",
                                "Click a task in the list first.")
            return None
        return self.tasks[int(sel[0])]

    def add_task(self):
        result = TaskDialog(self).result
        if result:
            result["status"] = "Pending"
            self.tasks.append(result)
            self.save()
            self.nb.select(0)

    def edit_task(self):
        task = self.selected_task()
        if task is None:
            return
        result = TaskDialog(self, task).result
        if result:
            task.update(result)
            self.save()

    def toggle_done(self):
        task = self.selected_task()
        if task is None:
            return
        task["status"] = ("Pending" if task["status"] == "Completed"
                          else "Completed")
        self.save()

    def delete_task(self):
        task = self.selected_task()
        if task is None:
            return
        if messagebox.askyesno("Delete task",
                               f"Delete '{task['subject']} - {task['task']}'?"):
            self.tasks.remove(task)
            self.save()

    def on_close(self):
        save_tasks(self.tasks)
        self.destroy()


if __name__ == "__main__":
    App().mainloop()
