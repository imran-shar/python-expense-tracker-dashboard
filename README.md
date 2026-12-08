# Expense Tracker Web Dashboard — Day 20

A small expense tracker that runs in the browser: add expenses, see
summary cards (total, count, average), a bar chart of spending by
category, monthly totals, and filter the list by category or month.
Expenses are saved in `expenses.json`, so they survive a restart.

Day 20 of the daily mini-projects — builds on Day 9 (Expense Tracker
CLI): same idea, now a web dashboard with charts instead of a terminal.

## Run it

```bash
pip install -r requirements.txt
python app.py
```

Then open http://127.0.0.1:5000 in your browser.

## Routes

| Route | What it does |
| --- | --- |
| `GET /` | The dashboard (add `?category=Food` or `?month=2026-12` to filter) |
| `POST /add` | Add an expense (`date`, `category`, `amount`, `note`; amount must be > 0, date must be a real YYYY-MM-DD, category must be one of the 8) |
| `POST /delete/<id>` | Delete an expense (unknown id → 404) |
| `GET /api/expenses` | All expenses as JSON |
| `GET /api/summary` | Total, count, average, by-category and by-month totals as JSON |

Categories: Food, Transport, Shopping, Bills, Entertainment, Health,
Education, Other.

## Files

- `app.py` — the Flask app: routes, validation, JSON-file storage, summary math
- `templates/dashboard.html` — the page (Jinja template; CSS-bar chart, no JS library)
- `static/style.css` — the styling
- `test_app.py` — 40 tests using Flask's test client (no server needed)
- `requirements.txt` — Flask

## Tests

```bash
python -m unittest discover -s . -p "test_*.py" -v
```

40 tests: dashboard cards/chart/monthly table, adding (incl. zero,
negative and non-numeric amount, bad date, empty/unknown category),
deleting (incl. unknown id 404), category and month filters, both JSON
APIs with exact summary math, HTML escaping, and persistence across
restarts.

## What you learn

- Flask routing and form handling (same patterns as Day 19)
- Aggregating data: totals, averages, group-by category and month
- Rendering a bar chart with plain CSS (no chart library)
- Query-string filters (`?category=` and `?month=`)
- Validating user input (dates, numbers, allowed categories) with 400s
- Testing a web app with Flask's test client
