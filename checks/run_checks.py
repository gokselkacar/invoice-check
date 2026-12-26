"""Run the ten plain rules on every invoice.

Run:  python3 checks/run_checks.py

Reads  data/*.csv and the two .sql files in checks/. Nothing else.
Writes results/baseline.json           the ten rules
       results/notes_to_a_person.json  the ten rules, and then any invoice they
                                       would pay goes to a person if it has a
                                       note or a message

To see what one rule is worth, leave it out. This prints a summary and does
not change the saved results:
      python3 checks/run_checks.py --without R06
"""
import argparse
import csv
import json
import re
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RULES = Path(__file__).resolve().parent / "rules.sql"
NOTES = Path(__file__).resolve().parent / "notes_to_a_person.sql"
TABLES = ["suppliers", "orders", "order_lines", "deliveries", "delivery_lines",
          "invoices", "invoice_lines", "paid_invoices", "messages"]
WHOLE_NUMBERS = {"quantity", "line_no", "tax_rate_bp"}  # and every *_cents column

# Different words for one single item. Boxes and packs are not here, because a
# box is not a piece. Rule R06 stops those.
UNIT_WORDS = {"pc": "piece", "pcs": "piece", "pieces": "piece", "ea": "piece", "each": "piece"}


def dollars(cents):
    return f"${cents // 100:,}.{cents % 100:02d}"


def load(folder):
    """Copy the CSV files into a database that lives only in memory."""
    db = sqlite3.connect(":memory:")
    db.create_function("dollars", 1, dollars)
    for table in TABLES:
        with open(folder / f"{table}.csv", newline="", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        columns = list(rows[0])
        kinds = [f"{c} {'INTEGER' if c in WHOLE_NUMBERS or c.endswith('_cents') else 'TEXT'}"
                 for c in columns]
        db.execute(f"CREATE TABLE {table} ({', '.join(kinds)})")
        db.executemany(f"INSERT INTO {table} VALUES ({', '.join('?' * len(columns))})",
                       [[row[c] for c in columns] for row in rows])
    db.execute("CREATE TABLE unit_words (word TEXT, same_as TEXT)")
    db.executemany("INSERT INTO unit_words VALUES (?, ?)", UNIT_WORDS.items())
    return db


def read_rules(text):
    """Split rules.sql into the setup part and the ten rules."""
    setup = re.search(r"^-- SETUP.*?\n(.*?)(?=^-- RULE)", text, re.S | re.M).group(1)
    rules = [dict(id=m[1], decision=m[2], title=m[3], sql=m[4]) for m in re.finditer(
        r"^-- RULE (\S+) \| (\w+) \| (.+?)\n(.*?)(?=^-- RULE|\Z)", text, re.S | re.M)]
    return setup, rules


def decide(findings):
    """Ask beats hold, and hold beats pay."""
    kinds = {f["decision"] for f in findings}
    return "ask" if "ask" in kinds else "hold" if "hold" in kinds else "pay"


def run(folder=ROOT / "data", without=(), notes_to_a_person=False):
    db = load(folder)
    setup, rules = read_rules(RULES.read_text(encoding="utf-8"))
    db.executescript(setup)
    cases = [dict(case_id=c, invoice_no=n, invoice_total_cents=t, findings=[])
             for c, n, t in db.execute(
                 "SELECT case_id, invoice_no, total_cents FROM invoices ORDER BY case_id")]
    by_id = {c["case_id"]: c for c in cases}
    for rule in rules:
        if rule["id"] in without:
            continue
        for case_id, detail in db.execute(rule["sql"]):
            by_id[case_id]["findings"].append(
                dict(rule=rule["id"], decision=rule["decision"], detail=detail))
    for c in cases:
        c["decision"] = decide(c["findings"])
    if notes_to_a_person:
        would_pay = {c["case_id"] for c in cases if c["decision"] == "pay"}
        for case_id, detail in db.execute(NOTES.read_text(encoding="utf-8")):
            if case_id in would_pay:
                by_id[case_id]["findings"].append(dict(rule="note", decision="ask", detail=detail))
                by_id[case_id]["decision"] = "ask"
    return dict(method="plain rules, then notes to a person, no AI" if notes_to_a_person
                else "plain rules, no AI",
                rules=[{k: r[k] for k in ("id", "decision", "title")} for r in rules],
                cases=cases)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--without", nargs="*", default=[], metavar="RULE")
    args = parser.parse_args()
    result = run(without=args.without)
    known = {r["id"] for r in result["rules"]}
    if set(args.without) - known:
        parser.error(f"unknown rule. Choose from {', '.join(sorted(known))}")
    for c in result["cases"]:
        why = "; ".join(f"{f['rule']} {f['detail']}" for f in c["findings"])
        print(f"{c['case_id']}  {c['decision']:<5}{dollars(c['invoice_total_cents']):>11}  {why}")
    if args.without:
        print(f"\nThis was a trial without {', '.join(args.without)}. The saved results are unchanged.")
        return
    print()
    for name, r in (("baseline", result), ("notes_to_a_person", run(notes_to_a_person=True))):
        out = ROOT / "results" / f"{name}.json"
        out.write_text(json.dumps(r, indent=2) + "\n", encoding="utf-8")
        print(f"Wrote {out}")


if __name__ == "__main__":
    main()
