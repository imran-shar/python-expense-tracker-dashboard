"""Expense Tracker Web Dashboard - Day 20 of the daily mini projects.

A Flask web app: add expenses, see totals per category and per month,
filter the list, and delete entries. Expenses are stored in a JSON file
(expenses.json) so they survive restarts.

Builds on Day 9 (Expense Tracker CLI) - same idea, now a web dashboard
with summary cards and a category bar chart.

Run:
    pip install -r requirements.txt
    python app.py          (then open http://127.0.0.1:5000)
    # or: flask --app app run
"""

import json
import os
from datetime import date, datetime

from flask import Flask, abort, jsonify, redirect, render_template, request, url_for

app = Flask(__name__)
app.config["EXPENSE_FILE"] = os.environ.get(
    "EXPENSE_FILE", os.path.join(os.path.dirname(__file__), "expenses.json")
)

CATEGORIES = [
    "Food",
    "Transport",
    "Shopping",
    "Bills",
    "Entertainment",
    "Health",
    "Education",
    "Other",
]


def _load():
    """Read the expense store; start empty if the file does not exist yet."""
    path = app.config["EXPENSE_FILE"]
    if not os.path.exists(path):
        return {"next_id": 1, "expenses": []}
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    return {"next_id": data.get("next_id", 1), "expenses": data.get("expenses", [])}


def _save(data):
    path = app.config["EXPENSE_FILE"]
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


def _find(data, expense_id):
    for expense in data["expenses"]:
        if expense["id"] == expense_id:
            return expense
    return None


def _valid_date(value):
    """Return the value if it is a real YYYY-MM-DD date, else None."""
    try:
        datetime.strptime(value, "%Y-%m-%d")
    except (TypeError, ValueError):
        return None
    return value


def summarize(expenses):
    """Totals for a list of expenses: total, count, average, by category, by month."""
    total = round(sum(e["amount"] for e in expenses), 2)
    count = len(expenses)
    average = round(total / count, 2) if count else 0.0
    by_category = {c: 0.0 for c in CATEGORIES}
    for e in expenses:
        by_category[e["category"]] = round(by_category[e["category"]] + e["amount"], 2)
    by_category = {c: v for c, v in by_category.items() if v > 0}
    by_month = {}
    for e in expenses:
        month = e["date"][:7]
        by_month[month] = round(by_month.get(month, 0.0) + e["amount"], 2)
    by_month = dict(sorted(by_month.items()))
    return {
        "total": total,
        "count": count,
        "average": average,
        "by_category": by_category,
        "by_month": by_month,
    }


def _filtered():
    """All expenses, filtered by ?category= and ?month=YYYY-MM if given."""
    data = _load()
    expenses = data["expenses"]
    category = request.args.get("category", "").strip()
    month = request.args.get("month", "").strip()
    if category:
        expenses = [e for e in expenses if e["category"] == category]
    if month:
        expenses = [e for e in expenses if e["date"].startswith(month)]
    return data, expenses, category, month


@app.route("/")
def dashboard():
    data, expenses, category, month = _filtered()
    summary = summarize(data["expenses"])
    shown_total = round(sum(e["amount"] for e in expenses), 2)
    max_category = max(summary["by_category"].values(), default=0.0)
    months = sorted({e["date"][:7] for e in data["expenses"]})
    return render_template(
        "dashboard.html",
        expenses=expenses,
        summary=summary,
        shown_total=shown_total,
        max_category=max_category,
        categories=CATEGORIES,
        category=category,
        month=month,
        months=months,
        today=date.today().isoformat(),
    )


@app.route("/add", methods=["POST"])
def add():
    date_value = _valid_date(request.form.get("date", "").strip())
    category = request.form.get("category", "").strip()
    note = request.form.get("note", "").strip()
    try:
        amount = float(request.form.get("amount", "").strip())
    except (TypeError, ValueError):
        amount = 0.0
    if date_value is None:
        return "A valid date (YYYY-MM-DD) is required.", 400
    if category not in CATEGORIES:
        return "Category is required.", 400
    if amount <= 0:
        return "Amount must be greater than zero.", 400
    data = _load()
    data["expenses"].append(
        {
            "id": data["next_id"],
            "date": date_value,
            "category": category,
            "amount": round(amount, 2),
            "note": note,
        }
    )
    data["next_id"] += 1
    _save(data)
    return redirect(url_for("dashboard"))


@app.route("/delete/<int:expense_id>", methods=["POST"])
def delete(expense_id):
    data = _load()
    expense = _find(data, expense_id)
    if expense is None:
        abort(404)
    data["expenses"].remove(expense)
    _save(data)
    return redirect(url_for("dashboard"))


@app.route("/api/expenses")
def api_expenses():
    """JSON list of all expenses (handy for scripts and for testing)."""
    return jsonify(_load()["expenses"])


@app.route("/api/summary")
def api_summary():
    """JSON summary: total, count, average, by-category and by-month totals."""
    return jsonify(summarize(_load()["expenses"]))


if __name__ == "__main__":
    app.run(debug=True)
