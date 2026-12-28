"""Score the saved AI answers against the key. Follows answers/ai_rules.md. Writes results/ai_score.json. Asks no model."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
load = lambda p: json.loads((ROOT / p).read_text())
ORDER = ["sonnet", "haiku", "sol", "luna", "deepseek", "glm", "qwen4", "qwen35"]
FIXED = {"R01": "ask", "R02": "ask"}  # new bank account, no delivery note


def count(said, key):
    # C12 is a real bank change. Asking is right there, so it is not one of the 11 right invoices.
    wrong = [k for k in key if k["wrong_cents"] > 0]
    right = [k for k in key if k["decision"] == "pay"]
    passed = [k for k in wrong if said[k["case_id"]] == "pay"]
    return {
        "wrong_stopped": len(wrong) - len(passed), "wrong": len(wrong),
        "wrong_passed": [k["case_id"] for k in passed], "wrong_cents_passed": sum(k["wrong_cents"] for k in passed),
        "right_stopped": [k["case_id"] for k in right if said[k["case_id"]] != "pay"], "right": len(right),
        "same_as_key": sum(said[k["case_id"]] == k["decision"] for k in key),
        "same_or_other_fair_answer": sum(said[k["case_id"]] in (k["decision"], k["also_fair"]) for k in key), "cases": len(key),
    }


def main():
    key = load("answers/answer_key.json")
    base = {c["case_id"]: c for c in load("results/baseline.json")["cases"]}
    rules = {c: b["decision"] for c, b in base.items()}
    out = {"what_this_is": "Saved AI answers scored against a key prepared in advance. Each model read each invoice once.", "rules_alone": count(rules, key), "models": {}}
    for name in ORDER:
        path = ROOT / "results" / "ai" / f"{name}.json"
        if not path.exists():
            continue
        saved = json.loads(path.read_text())
        ai = {a["case_id"]: a["decision"] or "ask" for a in saved["answers"]}
        assert set(ai) == set(rules) == {k["case_id"] for k in key}
        fixed = {c: next((FIXED[f["rule"]] for f in base[c]["findings"] if f["rule"] in FIXED), ai[c]) for c in ai}
        both = {c: "pay" if ai[c] == rules[c] == "pay" else "stop" for c in ai}
        agree = count(both, key)
        for k in ("same_as_key", "same_or_other_fair_answer"):
            del agree[k]
        out["models"][name] = {
            "model": saved["model"], "failed": [a["case_id"] for a in saved["answers"] if a.get("failure")],
            "alone": count(ai, key), "with_two_fixed_checks": count(fixed, key), "both_must_agree": agree,
            "seconds_per_invoice": round(sorted(a["ms"] for a in saved["answers"])[15] / 1000, 1),
            "usd_for_30": round(sum(a.get("usd") or 0 for a in saved["answers"]), 4),
        }
    (ROOT / "results" / "ai_score.json").write_text(json.dumps(out, indent=1) + "\n")
    return out


if __name__ == "__main__":
    s = main()
    show = lambda n, r: print(f"{n:22} wrong stopped {r['wrong_stopped']}/{r['wrong']} passed {r['wrong_passed']}  right stopped {len(r['right_stopped'])}/{r['right']} {r['right_stopped']}  key {r.get('same_as_key', '-')}")
    show("ten checks", s["rules_alone"])
    for n, m in s["models"].items():
        show(n, m["alone"]), show("  + two fixed checks", m["with_two_fixed_checks"]), show("  both must agree", m["both_must_agree"])
        if m["failed"]: print("   failed", m["failed"])
