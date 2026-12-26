"""Compare both saved results with the answer key.

Run:  python3 answers/score.py

This script reads results/baseline.json, results/notes_to_a_person.json and
the key. It writes results/score.json.
Nothing is ever paid. "Passed" means the rules said pay.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def score(result, key):
    answers = {k["case_id"]: k for k in key}
    if set(answers) != {c["case_id"] for c in result["cases"]}:
        raise SystemExit("The results and the answer key do not cover the same cases.")
    rows = []
    for c in result["cases"]:
        k = answers[c["case_id"]]
        said, right = c["decision"], k["decision"]
        if said == right:
            outcome = "match"
        elif right == "pay":
            outcome = "good invoice stopped"
        elif said == "pay":
            outcome = "wrong invoice let through"
        else:
            outcome = "stopped, but hold and ask differ"
        rows.append(dict(case_id=c["case_id"], scenario=k["scenario"], rules_said=said,
                         answer=right, outcome=outcome, wrong_cents=k["wrong_cents"],
                         only_a_warning=k["only_a_warning"],
                         other_fair_answer=said == k["also_fair"]))

    def cents(test):
        return sum(r["wrong_cents"] for r in rows if test(r))

    def ids(test):
        return [r["case_id"] for r in rows if test(r)]

    good = ids(lambda r: r["answer"] == "pay")
    return dict(
        cases=len(rows),
        invoiced_cents=sum(k["invoice_total_cents"] for k in key),
        wrong_cents_total=cents(lambda r: True),
        wrong_cents_stopped=cents(lambda r: r["rules_said"] != "pay"),
        wrong_cents_stopped_on_a_warning=cents(
            lambda r: r["rules_said"] != "pay" and r["only_a_warning"]),
        wrong_cents_would_have_been_paid=cents(lambda r: r["rules_said"] == "pay"),
        good_invoices=len(good),
        good_stopped=ids(lambda r: r["outcome"] == "good invoice stopped"),
        wrong_let_through=ids(lambda r: r["outcome"] == "wrong invoice let through"),
        sent_to_a_person=ids(lambda r: r["rules_said"] == "ask"),
        held=ids(lambda r: r["rules_said"] == "hold"),
        ready_to_pay=ids(lambda r: r["rules_said"] == "pay"),
        same_as_key=len(ids(lambda r: r["outcome"] == "match")),
        same_as_key_or_other_fair_answer=len(ids(
            lambda r: r["outcome"] == "match" or r["other_fair_answer"])),
        by_case=rows)


def show(name, s, condition=""):
    d = lambda c: f"${c / 100:,.2f}"
    let_through = ", ".join(s["wrong_let_through"]) or "none"
    print(f"{name}")
    if condition:
        print(f"  {condition}")
    print(f"  Wrong money stopped               {d(s['wrong_cents_stopped'])} of {d(s['wrong_cents_total'])}")
    print(f"    of that, only a warning         {d(s['wrong_cents_stopped_on_a_warning'])}")
    print(f"  Passed by mistake                 {d(s['wrong_cents_would_have_been_paid'])} on {len(s['wrong_let_through'])} invoices: {let_through}")
    print(f"  Right invoices stopped by mistake {len(s['good_stopped'])} of {s['good_invoices']}: {', '.join(s['good_stopped'])}")
    print(f"  Sent to a person                  {len(s['sent_to_a_person'])}: {', '.join(s['sent_to_a_person'])}")
    print(f"  Held                              {len(s['held'])}")
    print(f"  Passed                            {len(s['ready_to_pay'])}. A person still approves each one.")
    print(f"  Same decision as the key          {s['same_as_key']} of {s['cases']}"
          f" ({s['same_as_key_or_other_fair_answer']} if the other fair answers count)\n")


def score_both():
    def read(path):
        return json.loads((ROOT / path).read_text(encoding="utf-8"))
    key = read("answers/answer_key.json")
    return {name: score(read(f"results/{name}.json"), key) for name in ("baseline", "notes_to_a_person")}


def main():
    both = score_both()
    (ROOT / "results/score.json").write_text(json.dumps(both, indent=2) + "\n", encoding="utf-8")
    print(f"{both['baseline']['cases']} invoices, worth ${both['baseline']['invoiced_cents'] / 100:,.2f}\n")
    show("The ten plain rules", both["baseline"])
    show("The ten rules, then every note goes to a person", both["notes_to_a_person"],
         "This assumes the person catches every mistake. That was not tested.")


if __name__ == "__main__":
    main()
