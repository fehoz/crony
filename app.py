"""crony - explain a 5-field cron expression in English and list its next run times."""
import json
import os
import tkinter as tk
from datetime import datetime, timedelta
from tkinter import ttk

MONTHS = ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"]
DAYS = ["sun", "mon", "tue", "wed", "thu", "fri", "sat"]
MONTH_NAMES = ["January", "February", "March", "April", "May", "June", "July", "August",
               "September", "October", "November", "December"]
DAY_NAMES = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]
FIELDS = (("minute", 0, 59, None), ("hour", 0, 23, None), ("day of month", 1, 31, None),
          ("month", 1, 12, MONTHS), ("day of week", 0, 7, DAYS))
MACROS = {"@yearly": "0 0 1 1 *", "@annually": "0 0 1 1 *", "@monthly": "0 0 1 * *",
          "@weekly": "0 0 * * 0", "@daily": "0 0 * * *", "@midnight": "0 0 * * *",
          "@hourly": "0 * * * *"}


def config_dir(name="crony"):
    base = os.environ.get("APPDATA") if os.name == "nt" else os.path.expanduser("~/.config")
    path = os.path.join(base or os.path.expanduser("~"), name)
    os.makedirs(path, exist_ok=True)
    return path


def parse_value(token, lo, hi, names, label):
    if names and token.lower() in names:
        return names.index(token.lower()) + (1 if label == "month" else 0)
    if not token.isdigit():
        raise ValueError("%s: '%s' is not a number or name" % (label, token))
    value = int(token)
    if not lo <= value <= hi:
        raise ValueError("%s: %d is outside %d-%d" % (label, value, lo, hi))
    return value


def parse_field(text, lo, hi, names, label):
    """Return the sorted set of values a single cron field matches."""
    values = set()
    for part in text.split(","):
        if not part:
            raise ValueError("%s: empty list item" % label)
        base, _, step = part.partition("/")
        step_n = 1
        if "/" in part:
            if not step.isdigit() or int(step) < 1:
                raise ValueError("%s: bad step '%s'" % (label, step))
            step_n = int(step)
        if base == "*":
            start, end = lo, hi
        elif "-" in base:
            a, _, b = base.partition("-")
            start, end = parse_value(a, lo, hi, names, label), parse_value(b, lo, hi, names, label)
            if start > end:
                raise ValueError("%s: range %s runs backwards" % (label, base))
        else:
            start = parse_value(base, lo, hi, names, label)
            end = hi if "/" in part else start
        values.update(range(start, end + 1, step_n))
    if label == "day of week":
        values = {v % 7 for v in values}
    return sorted(values)


def parse_cron(expr):
    expr = expr.strip()
    expr = MACROS.get(expr.lower(), expr)
    parts = expr.split()
    if len(parts) != 5:
        raise ValueError("Expected 5 fields (minute hour day month weekday), got %d" % len(parts))
    fields = [parse_field(p, lo, hi, names, label) for p, (label, lo, hi, names) in zip(parts, FIELDS)]
    return fields, parts


def next_runs(fields, parts, start, count=10):
    minutes, hours, doms, months, dows = fields
    dom_star, dow_star = parts[2].startswith("*"), parts[4].startswith("*")
    day = start.replace(hour=0, minute=0, second=0, microsecond=0)
    runs = []
    for _ in range(366 * 9):
        dow = (day.weekday() + 1) % 7
        dom_ok, dow_ok = day.day in doms, dow in dows
        ok = (dom_ok and dow_ok) if (dom_star or dow_star) else (dom_ok or dow_ok)
        if day.month in months and ok:
            for h in hours:
                for m in minutes:
                    moment = day.replace(hour=h, minute=m)
                    if moment > start:
                        runs.append(moment)
                        if len(runs) == count:
                            return runs
        day += timedelta(days=1)
    return runs


def join_words(items):
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def explain(fields, parts):
    minutes, hours, doms, months, dows = fields
    if parts[0].startswith("*/") and parts[1] == "*":
        when = "every %s minutes" % parts[0][2:]
    elif parts[0] == "*" and parts[1] == "*":
        when = "every minute"
    elif len(minutes) == 1 and len(hours) == 1:
        when = "at %02d:%02d" % (hours[0], minutes[0])
    else:
        mtxt = "every minute" if parts[0] == "*" else "at minute " + join_words([str(m) for m in minutes])
        htxt = "every hour" if parts[1] == "*" else "past hour " + join_words([str(h) for h in hours])
        when = mtxt + (", " + htxt if parts[1] != "*" else "")
    out = [when[0].upper() + when[1:]]
    if not parts[2].startswith("*"):
        out.append("on day %s of the month" % join_words([str(d) for d in doms]))
    if not parts[4].startswith("*"):
        out.append("on " + join_words([DAY_NAMES[d] for d in dows]))
    if not parts[3].startswith("*"):
        out.append("in " + join_words([MONTH_NAMES[m - 1] for m in months]))
    text = ", ".join(out)
    if not parts[2].startswith("*") and not parts[4].startswith("*"):
        text += " (cron runs when either the day of month or the weekday matches)"
    return text


class Crony:
    def __init__(self, root):
        self.root = root
        root.title("crony")
        root.geometry("620x560")
        self.path = os.path.join(config_dir(), "saved.json")
        self.saved = self.load()
        self.var = tk.StringVar(value="*/15 9-17 * * mon-fri")
        top = ttk.Frame(root, padding=8)
        top.pack(fill="x")
        entry = ttk.Entry(top, textvariable=self.var, font=("TkFixedFont", 14))
        entry.pack(side="left", fill="x", expand=True)
        entry.focus_set()
        ttk.Button(top, text="Save", command=self.save).pack(side="left", padx=4)
        self.error = ttk.Label(root, foreground="#b00020", padding=(8, 0))
        self.error.pack(fill="x")
        self.summary = ttk.Label(root, wraplength=580, font=("TkDefaultFont", 12), padding=8)
        self.summary.pack(fill="x")
        ttk.Label(root, text="Next 10 runs (local time)", padding=(8, 0)).pack(anchor="w")
        self.runs = tk.Listbox(root, height=10, font=("TkFixedFont", 11))
        self.runs.pack(fill="x", padx=8)
        ttk.Label(root, text="Saved (double-click to load, Delete to remove)", padding=(8, 6)).pack(anchor="w")
        self.box = tk.Listbox(root)
        self.box.pack(fill="both", expand=True, padx=8, pady=(0, 8))
        self.box.bind("<Double-Button-1>", self.load_selected)
        self.box.bind("<Delete>", self.delete_selected)
        self.var.trace_add("write", lambda *a: self.update())
        root.bind("<Control-s>", lambda e: self.save())
        self.refill()
        self.update()

    def update(self):
        self.runs.delete(0, "end")
        try:
            fields, parts = parse_cron(self.var.get())
        except ValueError as err:
            self.error.config(text=str(err))
            self.summary.config(text="")
            return
        self.error.config(text="")
        self.summary.config(text=explain(fields, parts))
        for moment in next_runs(fields, parts, datetime.now()):
            self.runs.insert("end", moment.strftime("%a %Y-%m-%d %H:%M"))

    def load(self):
        try:
            with open(self.path) as fh:
                return [str(x) for x in json.load(fh)]
        except (OSError, ValueError, TypeError):
            return []

    def store(self):
        with open(self.path, "w") as fh:
            json.dump(self.saved, fh)
        self.refill()

    def refill(self):
        self.box.delete(0, "end")
        for item in self.saved:
            self.box.insert("end", item)

    def save(self):
        text = " ".join(self.var.get().split())
        try:
            parse_cron(text)
        except ValueError:
            return
        if text not in self.saved:
            self.saved.append(text)
            self.store()

    def load_selected(self, event):
        sel = self.box.curselection()
        if sel:
            self.var.set(self.saved[sel[0]])

    def delete_selected(self, event):
        sel = self.box.curselection()
        if sel:
            del self.saved[sel[0]]
            self.store()


def main():
    root = tk.Tk()
    Crony(root)
    root.mainloop()


if __name__ == "__main__":
    main()
