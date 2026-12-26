"""Tests for the parts where a mistake would change a result.

Run:  python3 -m unittest discover -s tests -v
"""
import csv
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
for folder in ("generator", "checks", "answers", "page"):
    sys.path.insert(0, str(ROOT / folder))

import build  # noqa: E402
import make_data  # noqa: E402
import run_checks  # noqa: E402
import score  # noqa: E402


def read_json(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def read_csv(folder, table):
    with open(Path(folder) / f"{table}.csv", newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def edit_csv(folder, table, change):
    """Rewrite one CSV file after passing every row through change()."""
    path = Path(folder) / f"{table}.csv"
    rows = read_csv(folder, table)
    for row in rows:
        change(row)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


class Copy(unittest.TestCase):
    """Each test here works on its own copy of the data."""

    def setUp(self):
        self.folder = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.folder)
        for f in (ROOT / "data").glob("*.csv"):
            shutil.copy(f, self.folder)
        key = {k["scenario"]: k["case_id"] for k in read_json("answers/answer_key.json")}
        self.clean = key["clean_two_deliveries"]
        self.wrong_tax = key["wrong_tax_rate"]
        self.paid_twice = key["same_invoice_twice"]

    def result_for(self, case_id):
        cases = run_checks.run(self.folder)["cases"]
        return next(c for c in cases if c["case_id"] == case_id)

    def change_clean_invoice(self, **values):
        edit_csv(self.folder, "invoices",
                 lambda r: r.update(values) if r["case_id"] == self.clean else None)


class RuleEdges(Copy):
    def test_a_dollar_of_rounding_passes_and_a_dollar_and_a_cent_does_not(self):
        total = self.result_for(self.clean)["invoice_total_cents"]
        self.change_clean_invoice(total_cents=total + 100)
        self.assertEqual(self.result_for(self.clean)["decision"], "pay")
        self.change_clean_invoice(total_cents=total + 101)
        self.assertEqual(self.result_for(self.clean)["decision"], "hold")

    def test_a_changed_bank_account_goes_to_a_person_even_when_the_total_is_wrong_too(self):
        edit_csv(self.folder, "invoices",
                 lambda r: r.update(bank_last4="0000") if r["case_id"] == self.wrong_tax else None)
        found = self.result_for(self.wrong_tax)
        self.assertEqual({f["rule"] for f in found["findings"]}, {"R01", "R10"})
        self.assertEqual(found["decision"], "ask")

    def test_two_deliveries_are_added_together_before_comparing(self):
        self.assertEqual(self.result_for(self.clean)["decision"], "pay")
        order = next(r["order_no"] for r in read_csv(self.folder, "invoices")
                     if r["case_id"] == self.clean)
        last = [r["delivery_no"] for r in read_csv(self.folder, "deliveries")
                if r["order_no"] == order][-1]
        edit_csv(self.folder, "delivery_lines",
                 lambda r: r.update(quantity=int(r["quantity"]) - 1) if r["delivery_no"] == last else None)
        self.assertEqual([f["rule"] for f in self.result_for(self.clean)["findings"]], ["R09"])

    def test_a_paid_invoice_number_is_stopped_even_when_the_total_has_changed(self):
        # No case in the data does this. The other half of R04 needs an equal total.
        row = next(r for r in read_csv(self.folder, "invoices") if r["case_id"] == self.paid_twice)
        edit_csv(self.folder, "paid_invoices",
                 lambda r: r.update(total_cents=int(r["total_cents"]) - 5000)
                 if r["invoice_no"] == row["invoice_no"] else None)
        self.assertEqual([f["rule"] for f in self.result_for(self.paid_twice)["findings"]], ["R04"])

    def test_less_freight_than_agreed_is_not_stopped(self):
        row = next(r for r in read_csv(self.folder, "invoices") if r["case_id"] == self.clean)
        self.assertGreater(int(row["freight_cents"]), 500)
        self.change_clean_invoice(freight_cents=int(row["freight_cents"]) - 500,
                                  total_cents=int(row["total_cents"]) - 500)
        self.assertEqual(self.result_for(self.clean)["decision"], "pay")


class Separation(Copy):
    def test_checker_gives_the_recorded_result_with_no_answers_folder(self):
        # A copy of the project with only the checker and the CSV files.
        box = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, box)
        shutil.copytree(self.folder, box / "data")
        shutil.copytree(ROOT / "checks", box / "checks", ignore=shutil.ignore_patterns("__pycache__"))
        (box / "results").mkdir()
        subprocess.run([sys.executable, "checks/run_checks.py"], cwd=box, check=True, capture_output=True)
        for name in ("baseline.json", "notes_to_a_person.json"):
            self.assertEqual((box / "results" / name).read_text(),
                             (ROOT / "results" / name).read_text(), name)


class FrozenFiles(unittest.TestCase):
    def test_the_seed_rebuilds_the_frozen_data(self):
        tables, facts = make_data.build()
        for name, rows in tables.items():
            frozen = read_csv(ROOT / "data", name)
            self.assertEqual([{k: str(v) for k, v in r.items()} for r in rows], frozen, name)
        self.assertEqual(facts, read_json("answers/scenario_facts.json"))

    def test_recorded_score_matches_a_fresh_run(self):
        key = read_json("answers/answer_key.json")
        fresh = dict(baseline=score.score(run_checks.run(), key),
                     notes_to_a_person=score.score(run_checks.run(notes_to_a_person=True), key))
        self.assertEqual(fresh, read_json("results/score.json"))


class Score(unittest.TestCase):
    def test_dollars_and_mistakes_land_in_the_right_place(self):
        def answer(case_id, decision, wrong):
            return dict(case_id=case_id, scenario=case_id, decision=decision,
                        wrong_cents=wrong, also_fair=None, only_a_warning=case_id == "d", invoice_total_cents=1000)
        key = [answer("a", "pay", 0), answer("b", "hold", 700), answer("c", "hold", 40), answer("d", "ask", 5)]
        said = [("a", "ask"), ("b", "pay"), ("c", "hold"), ("d", "hold")]
        s = score.score(dict(cases=[dict(case_id=c, decision=d) for c, d in said]), key)
        self.assertEqual(s["wrong_cents_would_have_been_paid"], 700)
        self.assertEqual(s["wrong_cents_stopped"], 45)
        self.assertEqual(s["wrong_cents_stopped_on_a_warning"], 5)
        self.assertEqual(s["good_stopped"], ["a"])
        self.assertEqual(s["wrong_let_through"], ["b"])
        self.assertEqual(s["same_as_key"], 1)


class AiScore(unittest.TestCase):
    def test_the_ai_score_matches_the_saved_answers(self):
        # Counting again must give the numbers the page shows. No model runs.
        import score_ai
        before = read_json("results/ai_score.json")
        self.assertEqual(score_ai.main(), before)


class Page(unittest.TestCase):
    def test_the_page_is_built_from_the_current_results(self):
        # Fails when the template, the data or a result changed and nobody ran page/build.py.
        self.assertEqual((ROOT / "page/index.html").read_text(encoding="utf-8"), build.page(build.HOME),
                         "Run python3 page/build.py")


if __name__ == "__main__":
    unittest.main()
