"""Tests for the Expense Tracker Web Dashboard (Day 20).

Uses Flask's built-in test client - no server needs to run.
Each test gets a fresh temporary expenses.json file.
"""

import json
import os
import tempfile
import unittest

from app import app


class ExpenseDashboardTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.expense_file = os.path.join(self.tmp.name, "expenses.json")
        app.config["EXPENSE_FILE"] = self.expense_file
        app.testing = True
        self.client = app.test_client()

    def tearDown(self):
        self.tmp.cleanup()

    def _add(self, date="2026-12-01", category="Food", amount="100", note="",
             expect=302):
        resp = self.client.post("/add", data={
            "date": date, "category": category, "amount": amount, "note": note,
        })
        self.assertEqual(resp.status_code, expect)
        return resp

    def _expenses(self):
        with open(self.expense_file, encoding="utf-8") as f:
            return json.load(f)["expenses"]

    def _seed(self):
        """Food 100 + Food 50 (Dec), Transport 200 (Nov), Bills 300 (Dec)."""
        self._add("2026-12-01", "Food", "100", "Lunch")
        self._add("2026-12-05", "Food", "50", "Snacks")
        self._add("2026-11-20", "Transport", "200", "Bus pass")
        self._add("2026-12-10", "Bills", "300", "Electricity")

    # --- dashboard ---

    def test_dashboard_loads(self):
        resp = self.client.get("/")
        self.assertEqual(resp.status_code, 200)
        self.assertIn(b"Expense Dashboard", resp.data)
        self.assertIn(b"Add expense", resp.data)

    def test_dashboard_empty_message(self):
        resp = self.client.get("/")
        self.assertIn(b"No expenses here yet", resp.data)
        self.assertIn(b"0.00", resp.data)  # total card shows 0.00

    def test_dashboard_shows_added_expense(self):
        self._add(note="Lunch")
        resp = self.client.get("/")
        self.assertIn(b"Lunch", resp.data)
        self.assertIn(b"Food", resp.data)
        self.assertIn(b"100.00", resp.data)

    def test_dashboard_summary_cards(self):
        self._seed()
        resp = self.client.get("/")
        self.assertIn(b"650.00", resp.data)  # total
        self.assertIn(b"162.50", resp.data)  # average of 4
        # category bar chart rows appear
        self.assertIn(b"Bills", resp.data)
        self.assertIn(b"300.00", resp.data)

    def test_dashboard_monthly_table(self):
        self._seed()
        resp = self.client.get("/")
        self.assertIn(b"2026-11", resp.data)
        self.assertIn(b"200.00", resp.data)
        self.assertIn(b"2026-12", resp.data)
        self.assertIn(b"450.00", resp.data)

    def test_dashboard_bar_width_max_category_100_percent(self):
        self._seed()
        resp = self.client.get("/")
        # Bills (300) is the biggest category -> its bar is 100%
        self.assertIn(b"width: 100.0%", resp.data)
        # Food (150 of 300) -> 50%
        self.assertIn(b"width: 50.0%", resp.data)

    # --- adding expenses ---

    def test_add_valid_redirects_home(self):
        resp = self._add()
        self.assertIn("/", resp.headers["Location"])

    def test_add_persists_in_json(self):
        self._add(note="Lunch")
        self.assertTrue(os.path.exists(self.expense_file))
        expenses = self._expenses()
        self.assertEqual(len(expenses), 1)
        self.assertEqual(expenses[0]["date"], "2026-12-01")
        self.assertEqual(expenses[0]["category"], "Food")
        self.assertEqual(expenses[0]["amount"], 100.0)
        self.assertEqual(expenses[0]["note"], "Lunch")

    def test_add_multiple_get_incrementing_ids(self):
        self._add()
        self._add()
        self._add()
        ids = [e["id"] for e in self._expenses()]
        self.assertEqual(ids, [1, 2, 3])

    def test_add_zero_amount_rejected(self):
        resp = self._add(amount="0", expect=400)
        self.assertIn(b"greater than zero", resp.data)
        self.assertFalse(os.path.exists(self.expense_file))

    def test_add_negative_amount_rejected(self):
        resp = self._add(amount="-25", expect=400)
        self.assertIn(b"greater than zero", resp.data)

    def test_add_non_numeric_amount_rejected(self):
        resp = self._add(amount="abc", expect=400)
        self.assertIn(b"greater than zero", resp.data)

    def test_add_missing_amount_rejected(self):
        resp = self._add(amount="", expect=400)
        self.assertIn(b"greater than zero", resp.data)

    def test_add_bad_date_rejected(self):
        resp = self._add(date="2026-13-40", expect=400)
        self.assertIn(b"valid date", resp.data)

    def test_add_wrong_date_format_rejected(self):
        resp = self._add(date="01/12/2026", expect=400)
        self.assertIn(b"valid date", resp.data)

    def test_add_missing_date_rejected(self):
        resp = self._add(date="", expect=400)
        self.assertIn(b"valid date", resp.data)

    def test_add_empty_category_rejected(self):
        resp = self._add(category="", expect=400)
        self.assertIn(b"Category is required", resp.data)

    def test_add_unknown_category_rejected(self):
        resp = self._add(category="Gambling", expect=400)
        self.assertIn(b"Category is required", resp.data)

    def test_add_trims_note_and_rounds_amount(self):
        self._add(amount="99.999", note="  Groceries  ")
        expense = self._expenses()[0]
        self.assertEqual(expense["amount"], 100.0)
        self.assertEqual(expense["note"], "Groceries")

    def test_add_via_get_not_allowed(self):
        resp = self.client.get("/add")
        self.assertEqual(resp.status_code, 405)

    # --- deleting ---

    def test_delete_removes_expense(self):
        self._add(note="Lunch")
        resp = self.client.post("/delete/1")
        self.assertEqual(resp.status_code, 302)
        self.assertEqual(self._expenses(), [])
        page = self.client.get("/")
        self.assertNotIn(b"Lunch", page.data)

    def test_delete_unknown_id_404(self):
        resp = self.client.post("/delete/99")
        self.assertEqual(resp.status_code, 404)

    def test_delete_leaves_other_expenses(self):
        self._add(note="One")
        self._add(note="Two")
        self.client.post("/delete/1")
        expenses = self._expenses()
        self.assertEqual(len(expenses), 1)
        self.assertEqual(expenses[0]["note"], "Two")

    def test_delete_via_get_not_allowed(self):
        self._add()
        resp = self.client.get("/delete/1")
        self.assertEqual(resp.status_code, 405)

    # --- filters ---

    def test_filter_by_category(self):
        self._seed()
        resp = self.client.get("/?category=Food")
        self.assertIn(b"Lunch", resp.data)
        self.assertIn(b"Snacks", resp.data)
        self.assertNotIn(b"Bus pass", resp.data)
        self.assertNotIn(b"Electricity", resp.data)

    def test_filter_by_month(self):
        self._seed()
        resp = self.client.get("/?month=2026-11")
        self.assertIn(b"Bus pass", resp.data)
        self.assertNotIn(b"Lunch", resp.data)
        self.assertNotIn(b"Electricity", resp.data)

    def test_filter_category_and_month_together(self):
        self._seed()
        resp = self.client.get("/?category=Food&month=2026-12")
        self.assertIn(b"Lunch", resp.data)
        self.assertIn(b"Snacks", resp.data)
        self.assertNotIn(b"Bus pass", resp.data)

    def test_filter_shows_filtered_total(self):
        self._seed()
        resp = self.client.get("/?category=Food")
        self.assertIn(b"filtered: 150.00", resp.data)

    def test_filter_no_match_shows_empty(self):
        self._seed()
        resp = self.client.get("/?category=Health")
        self.assertIn(b"No expenses here yet", resp.data)

    # --- JSON apis ---

    def test_api_expenses_empty_list(self):
        resp = self.client.get("/api/expenses")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.get_json(), [])

    def test_api_expenses_returns_added(self):
        self._add(note="Lunch")
        self._add(note="Bus", category="Transport", amount="200")
        data = self.client.get("/api/expenses").get_json()
        self.assertEqual(len(data), 2)
        self.assertEqual(data[0]["note"], "Lunch")
        self.assertEqual(data[1]["category"], "Transport")

    def test_api_summary_empty(self):
        data = self.client.get("/api/summary").get_json()
        self.assertEqual(data["total"], 0)
        self.assertEqual(data["count"], 0)
        self.assertEqual(data["average"], 0.0)
        self.assertEqual(data["by_category"], {})
        self.assertEqual(data["by_month"], {})

    def test_api_summary_totals(self):
        self._seed()
        data = self.client.get("/api/summary").get_json()
        self.assertEqual(data["total"], 650.0)
        self.assertEqual(data["count"], 4)
        self.assertEqual(data["average"], 162.5)

    def test_api_summary_by_category(self):
        self._seed()
        by_category = self.client.get("/api/summary").get_json()["by_category"]
        self.assertEqual(by_category, {"Food": 150.0, "Transport": 200.0,
                                       "Bills": 300.0})

    def test_api_summary_by_month(self):
        self._seed()
        by_month = self.client.get("/api/summary").get_json()["by_month"]
        self.assertEqual(by_month, {"2026-11": 200.0, "2026-12": 450.0})

    def test_api_summary_updates_after_delete(self):
        self._seed()
        self.client.post("/delete/4")  # Bills 300
        data = self.client.get("/api/summary").get_json()
        self.assertEqual(data["total"], 350.0)
        self.assertNotIn("Bills", data["by_category"])

    # --- safety & persistence ---

    def test_html_in_note_is_escaped(self):
        self._add(note="<script>alert(1)</script>")
        resp = self.client.get("/")
        self.assertNotIn(b"<script>alert(1)</script>", resp.data)
        self.assertIn(b"&lt;script&gt;", resp.data)

    def test_expenses_visible_to_a_second_client(self):
        self._add(note="Lunch")
        other = app.test_client()
        resp = other.get("/")
        self.assertIn(b"Lunch", resp.data)

    def test_next_id_survives_restart(self):
        self._add(note="One")
        self._add(note="Two")
        self.client.post("/delete/1")
        self._add(note="Three")
        ids = [e["id"] for e in self._expenses()]
        self.assertEqual(ids, [2, 3])

    def test_data_reloads_from_file(self):
        # Write a file directly, as if a previous run left it behind.
        with open(self.expense_file, "w", encoding="utf-8") as f:
            json.dump({"next_id": 5, "expenses": [
                {"id": 4, "date": "2026-12-03", "category": "Health",
                 "amount": 75.5, "note": "Pharmacy"},
            ]}, f)
        resp = self.client.get("/")
        self.assertIn(b"Pharmacy", resp.data)
        self.assertIn(b"75.50", resp.data)
        data = self.client.get("/api/summary").get_json()
        self.assertEqual(data["total"], 75.5)


if __name__ == "__main__":
    unittest.main()
