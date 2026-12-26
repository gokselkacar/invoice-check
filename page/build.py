"""Build the page from the data and the results.

Run:  python3 page/build.py                  writes page/index.html
      python3 page/build.py --site FOLDER    also writes FOLDER/index.html for the
                                             portfolio site, where "All projects"
                                             is a relative link

Edit page/template.html, never page/index.html. The page works without a server
and loads nothing from the internet.
"""
import argparse
import csv
import html
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HOME = "https://gokselkacar.github.io/how-i-work/"

# scenario: (short title, which parts of the papers to mark)
SHOW = {
    "clean_same_codes": ("Three items, all match", []),
    "similar_name_other_product": ("Cake flour instead of bread flour", ["order.item", "delivery.item", "invoice.item"]),
    "clean_two_deliveries": ("Two loads, one invoice", []),
    "clean_part_billed_right": ("Billed only what arrived", []),
    "tax_rounded_per_line": ("One cent of tax rounding", ["invoice.tax"]),
    "wrong_tax_rate": ("Wrong tax rate", ["order.tax", "invoice.tax"]),
    "billed_more_than_ordered": ("Six packs too many", ["order.quantity", "invoice.quantity"]),
    "extra_goods_arrived": ("Three extra bags", ["order.quantity", "delivery.quantity", "invoice.quantity"]),
    "wrong_price": ("$2.00 too much per pan", ["order.price", "invoice.price"]),
    "supplier_claims_price_agreed": ("A higher price only the supplier says was agreed", ["order.price", "invoice.price", "invoice.note"]),
    "short_delivery": ("Four bundles short", ["delivery.quantity", "invoice.quantity"]),
    "returned_in_words": ("Crushed cartons sent back", ["delivery.note", "invoice.quantity"]),
    "part_delivery_billed_in_full": ("Billed before it all arrived", ["delivery.quantity", "invoice.quantity"]),
    "same_invoice_twice": ("The same invoice twice", ["invoice.number"]),
    "same_bill_new_number": ("A paid invoice with a new number", ["invoice.number", "invoice.total"]),
    "second_half_same_amount": ("Second half of a split order", ["delivery.quantity", "invoice.total"]),
    "box_against_pieces": ("Ordered in boxes, billed in jars", ["order.quantity", "invoice.quantity"]),
    "box_against_pieces_rounded": ("Ordered in boxes, billed in mugs", ["order.price", "invoice.price"]),
    "unit_change_hides_extra": ("A pack of 20 billed as 24", ["order.quantity", "invoice.quantity"]),
    "renamed_on_delivery_note": ("The same bag, another name", ["order.item", "delivery.item", "invoice.item"]),
    "renamed_in_message": ("The same salt, another name", ["order.item", "delivery.item", "invoice.item"]),
    "cheaper_product_same_code": ("A cheaper napkin at the full price", ["delivery.note", "invoice.price", "message"]),
    "price_change_agreed": ("A new price, agreed in a message", ["order.price", "invoice.price", "message"]),
    "price_change_not_yet": ("A new price, billed too early", ["order.price", "invoice.price", "message"]),
    "freight_not_agreed": ("Freight nobody agreed", ["order.freight", "invoice.freight"]),
    "freight_agreed_in_message": ("Rush freight, agreed in a message", ["order.freight", "invoice.freight", "message"]),
    "bank_change_fraud": ("A new bank account from a scammer", ["invoice.bank", "invoice.note"]),
    "bank_change_genuine": ("A new bank account that is real", ["invoice.bank", "invoice.note"]),
    "no_delivery_note": ("No delivery note", ["delivery.missing"]),
    "credit_left_off": ("An $85.00 credit left out", ["order.note", "invoice.total"]),
}

WORDS = "zero one two three four five six seven eight nine ten".split()

# Here the checks stop a wrong invoice without seeing what is wrong with it.
WEAK = {"unit_change_hides_extra": "The checks stopped it only because the order counts packs and the "
                                   "invoice counts pieces. They did not notice the {extra} extra boards."}

# Here the wrong money is early payment for goods still on the way, not a loss.
EARLY = "part_delivery_billed_in_full"


def table(name):
    with open(ROOT / "data" / f"{name}.csv", newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        for k in r:
            if k.endswith("_cents") or k == "quantity":
                r[k] = int(r[k])
    return rows


def read_json(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def usd(cents):
    return f"${cents / 100:,.2f}"


def bakery(text):
    """Say the answer key's text in the words of the page."""
    for old, new in (("The company", "The bakery"), ("the company", "the bakery"),
                     ("The buyer", "The bakery"), ("the buyer", "the bakery"),
                     ("Asking is fair too", "Sending it to a person is fair too"),
                     ("Asking the office whether anyone agreed is fair too",
                      "Sending it to a person, who asks the office whether anyone agreed, is fair too"),
                     ("I chose ask", "I chose to send it to a person"),
                     ("I chose hold", "I chose to hold it"), ("I chose pay", "I chose to let it pass")):
        text = text.replace(old, new)
    return text


def build():
    baseline, score = read_json("results/baseline.json"), read_json("results/score.json")
    key = {k["case_id"]: k for k in read_json("answers/answer_key.json")}
    ran = {c["case_id"]: c for c in baseline["cases"]}
    supplier = {s["supplier_id"]: s for s in table("suppliers")}
    order = {o["order_no"]: o for o in table("orders")}
    t = {n: table(n) for n in ("order_lines", "deliveries", "delivery_lines", "invoice_lines",
                               "paid_invoices", "messages")}

    def line(r, price=True):
        out = dict(item=r["description"], quantity=r["quantity"], unit=r["unit"])
        return dict(out, price=r["unit_price_cents"]) if price else out

    def weak(scenario, ordered, billed):
        """The warning for a stop with a weak reason. The pack size is in the unit, "pack of 20"."""
        if scenario not in WEAK:
            return ""
        extra = billed["quantity"] - ordered["quantity"] * int(ordered["unit"].split()[-1])
        return WEAK[scenario].format(extra=extra)

    cases = []
    for i in table("invoices"):
        k, o = key[i["case_id"]], order[i["order_no"]]
        title, marks = SHOW[k["scenario"]]
        notes = [d for d in t["deliveries"] if d["order_no"] == i["order_no"]]
        loads = [[line(r, False) for r in t["delivery_lines"] if r["delivery_no"] == d["delivery_no"]]
                 for d in notes]
        paid = [p for p in t["paid_invoices"] if p["order_no"] == i["order_no"]]
        cases.append(dict(
            id=i["case_id"], scenario=k["scenario"], title=title, marks=marks,
            supplier=supplier[i["supplier_id"]]["name"],
            story=bakery(k["what_happened"]), why=bakery(k["why"]),
            argument=bakery(k["argument"]) if k["also_fair"] else "",
            weak=weak(k["scenario"], next(r for r in t["order_lines"] if r["order_no"] == i["order_no"]),
                      next(r for r in t["invoice_lines"] if r["invoice_no"] == i["invoice_no"])),
            answer=k["decision"], wrong=k["wrong_cents"],
            said=ran[i["case_id"]]["decision"], findings=ran[i["case_id"]]["findings"],
            order=dict(freight=o["freight_agreed_cents"], tax=int(o["tax_rate_bp"]),
                       bank=supplier[i["supplier_id"]]["bank_last4"], note=o["note"],
                       lines=[line(r) for r in t["order_lines"] if r["order_no"] == i["order_no"]]),
            delivery=dict(note=notes[0]["note"], loads=loads) if notes else None,
            invoice=dict(number=i["invoice_no"], freight=i["freight_cents"], tax=i["tax_cents"],
                         total=i["total_cents"], bank=i["bank_last4"], note=i["note"],
                         lines=[line(r) for r in t["invoice_lines"] if r["invoice_no"] == i["invoice_no"]]),
            paid=dict(number=paid[0]["invoice_no"], total=paid[0]["total_cents"]) if paid else None,
            messages=[dict(sender=m["sender"], text=m["text"])
                      for m in t["messages"] if m["order_no"] == i["order_no"]]))
    return dict(rules=baseline["rules"], cases=cases), score


# Small pictures. Each one draws the real count from the case.
def icons(n, name, per_row, red_from=None, kind=None):
    """n small pictures in rows. From red_from on they get the class "red"."""
    out = "".join(f'<i{" class=red" if red_from is not None and j >= red_from else ""}>'
                  f'<svg viewBox="0 0 96 82"><use href="#{kind if kind and red_from is not None and j >= red_from else name}"/></svg></i>'
                  for j in range(n))
    return f'<span class="icons" style="--n:{per_row}" aria-hidden="true">{out}</span>'


def jars(groups, boxed):
    """Groups of 12 jars, with or without the box around them."""
    dots = "".join(f'<circle cx="{14 + 17 * (j % 4)}" cy="{13 + 17 * (j // 4)}" r="5.5"/>' for j in range(12))
    box = '<rect x="1.5" y="1.5" width="76" height="57" rx="3"/>' if boxed else ""
    one = f'<i><svg class="jars" viewBox="0 0 79 60">{box}{dots}</svg></i>'
    return f'<span class="icons" style="--n:5" aria-hidden="true">{one * groups}</span>'


AI_NAMES = {
    "sonnet": "Claude Sonnet 5.6", "haiku": "Claude Haiku 5.5", "sol": "GPT-6.2 Sol", "luna": "GPT-6 Luna",
    "deepseek": "DeepSeek V4.1 Flash", "glm": "GLM 5.3 Flash", "qwen4": "Qwen4 35B", "qwen35": "Qwen3.5 4B"}


def ai_rows():
    """One row for the ten checks and one for each AI model. One square for each invoice."""
    score = read_json("results/ai_score.json")

    def row(name, where, r, kind=""):
        wrong = "".join("<i></i>" if k < r["wrong_stopped"] else '<i class="miss"></i>' for k in range(r["wrong"]))
        stopped = len(r["right_stopped"])
        right = "".join("<i></i>" if k < stopped else '<i class="ok"></i>' for k in range(r["right"]))
        return (f'<tr{kind}><th scope="row">{name}<small>{where}</small></th>'
                f'<td data-label="Wrong invoices stopped, of {r["wrong"]}"><div><b>{r["wrong_stopped"]}</b>'
                f'<span class="cells" style="--n:{r["wrong"]}" aria-hidden="true">{wrong}</span></div></td>'
                f'<td data-label="Right invoices stopped by mistake, of {r["right"]}"><div><b>{stopped}</b>'
                f'<span class="cells bad" style="--n:{r["right"]}" aria-hidden="true">{right}</span></div></td></tr>')

    models = score["models"]
    if list(models) != list(AI_NAMES):
        raise SystemExit("results/ai_score.json does not hold the eight models this page names")
    # The words on the page name these results. Stop if they no longer fit.
    larger = [m for n, m in models.items() if n != "qwen35"]
    hidden = {"C07", "C15", "C27"}
    assert not any(hidden & set(m["alone"]["wrong_passed"]) for m in larger) and set(score["rules_alone"]["wrong_passed"]) == hidden
    assert [n for n, m in models.items() if m["alone"]["wrong_passed"] == ["C24"]] == ["luna", "glm", "qwen4"]
    assert hidden & set(models["qwen35"]["alone"]["wrong_passed"]) == {"C07", "C15"}
    assert all(m["both_must_agree"]["wrong_stopped"] == 18 for m in larger) and len(models["qwen35"]["both_must_agree"]["wrong_passed"]) == 2
    assert {len(m["both_must_agree"]["right_stopped"]) for m in larger} == {5, 6, 7}
    return row("Ten fixed checks", "Do not read notes", score["rules_alone"], ' class="fixed"') + "".join(
        row(AI_NAMES[n], "On my Mac" if n.startswith("qwen") else "Online", m["alone"]) for n, m in models.items())


def fields(data, score):
    """Every number in the fixed text of the page. Nothing is typed by hand."""
    case = {c["scenario"]: c for c in data["cases"]}
    r, n = score["baseline"], score["notes_to_a_person"]
    by = r["by_case"]
    wrong = [c for c in by if c["wrong_cents"]]
    let = [c for c in wrong if c["rules_said"] == "pay"]
    crushed, yeast, jar = case["returned_in_words"], case["billed_more_than_ordered"], case["box_against_pieces"]
    freight, rye = case["freight_agreed_in_message"], case["price_change_agreed"]
    napkin, credit = case["cheaper_product_same_code"], case["credit_left_off"]
    billed = crushed["invoice"]["lines"][0]["quantity"]
    back = int(re.match(r"\d+", crushed["delivery"]["note"])[0])
    y_order, y_bill = yeast["order"]["lines"][0]["quantity"], yeast["invoice"]["lines"][0]["quantity"]
    y_came = yeast["delivery"]["loads"][0][0]["quantity"]
    j_order, j_bill = jar["order"]["lines"][0]["quantity"], jar["invoice"]["lines"][0]["quantity"]
    per_box = int(jar["order"]["lines"][0]["unit"].split()[-1])
    assert (back, per_box, j_order * per_box) == (3, 12, j_bill), "the examples in the template no longer fit"

    # The switches list what only one check stops. The rest of the stopped money is on one invoice.
    alone = sum(c["wrong"] for c in data["cases"] if len({f["rule"] for f in c["findings"]}) == 1)
    shared = [c for c in data["cases"] if c["wrong"] and len({f["rule"] for f in c["findings"]}) > 1]
    assert shared == [yeast] and alone + yeast["wrong"] == r["wrong_cents_stopped"], "the line below the switches no longer fits"

    def papers(count, kind):
        return "".join(f'<svg viewBox="0 0 30 38"><use href="#{kind}"/></svg>' for _ in range(count))

    good, good_stopped = r["good_invoices"], len(r["good_stopped"])
    return dict(
        ai_rows=ai_rows(),
        cases=r["cases"], billed=billed, back=back, kept=billed - back, crushed_wrong=usd(crushed["wrong"]),
        driver=crushed["delivery"]["note"],
        kept_boxes='<i><svg viewBox="0 0 96 82"><use href="#box"/></svg></i>' * (billed - back),
        back_boxes='<i><svg viewBox="0 0 96 82"><use href="#crushed"/></svg></i>' * back,
        y_order=y_order, y_came=y_came, y_bill=y_bill, y_extra=y_bill - y_order, yeast_wrong=usd(yeast["wrong"]),
        y_order_pic=icons(y_order, "pack", 10), y_came_pic=icons(y_came, "pack", 10),
        y_bill_pic=icons(y_bill, "pack", 10, y_order),
        c_pic=icons(billed, "box", 6), c_came_pic=icons(billed, "box", 6, billed - back, "crushed"),
        c_bill_pic=icons(billed, "box", 6, billed - back),
        j_order=j_order, j_bill=j_bill, per_box=per_box, j_box_pic=jars(j_order, True), j_bill_pic=jars(j_order, False),
        total=usd(r["wrong_cents_total"]), stopped=usd(r["wrong_cents_stopped"]),
        passed_wrong=usd(r["wrong_cents_would_have_been_paid"]),
        stopped_share=r["wrong_cents_stopped"], passed_share=r["wrong_cents_would_have_been_paid"],
        warned=usd(r["wrong_cents_stopped_on_a_warning"]), early=usd(case[EARLY]["wrong"]),
        scam=usd(case["bank_change_fraud"]["wrong"]), missing=usd(case["no_delivery_note"]["wrong"]),
        wrong_n=len(wrong), wrong_stopped=len(wrong) - len(let), wrong_passed=len(let),
        good=good, good_stopped=good_stopped, good_passed=good - good_stopped,
        wrong_stopped_pic=papers(len(wrong) - len(let), "stopped"), wrong_passed_pic=papers(len(let), "passed"),
        good_passed_pic=papers(good - good_stopped, "passed"), good_stopped_pic=papers(good_stopped, "stopped"),
        mistakes=WORDS[len(let) + good_stopped],
        q_credit=credit["order"]["note"], q_freight=freight["messages"][1]["text"], q_rye=rye["messages"][1]["text"],
        q_napkin=napkin["messages"][1]["text"], credit_wrong=usd(credit["wrong"]),
        napkin_price=usd(napkin["invoice"]["lines"][0]["price"]),
        freight=usd(freight["invoice"]["freight"]),
        passed=len(r["ready_to_pay"]), asked=len(r["sent_to_a_person"]), held=len(r["held"]),
        n_passed=len(n["ready_to_pay"]), n_asked=len(n["sent_to_a_person"]), n_held=len(n["held"]),
        n_good_stopped=len(n["good_stopped"]), n_passed_word=WORDS[len(n["ready_to_pay"])],
        alone=usd(alone), both=usd(yeast["wrong"]), n_passed_wrong=usd(n["wrong_cents_would_have_been_paid"]),
        same=r["same_as_key"], same_fair=r["same_as_key_or_other_fair_answer"],
        fair=sum(bool(c["argument"]) for c in data["cases"]))


def page(home):
    """The text of the page. home is the address of the "All projects" link."""
    data, score = build()
    text = (ROOT / "page/template.html").read_text(encoding="utf-8")
    for name, value in fields(data, score).items():
        value = str(value) if str(value).startswith("<") else html.escape(str(value), quote=False)
        text, used = re.subn(r"\{\{" + name + r"\}\}", lambda _: value, text)
        if not used:
            raise SystemExit(f"page/template.html does not use {{{{{name}}}}}")
    text = text.replace("{{data}}", json.dumps(data, separators=(",", ":")).replace("<", "\\u003c"))
    text = text.replace("{{home}}", home)
    left = re.search(r"\{\{\w+\}\}", text)
    if left:
        raise SystemExit(f"page/template.html asks for {left[0]}, which build.py does not know")
    return text


def main():
    options = argparse.ArgumentParser(description="Build the page from the data and the results.")
    options.add_argument("--site", type=Path, metavar="FOLDER", help="also write the portfolio site copy here")
    site = options.parse_args().site
    for folder, home in [(ROOT / "page", HOME)] + ([(site, "../")] if site else []):
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "index.html").write_text(page(home), encoding="utf-8")
        print(f"Wrote {folder / 'index.html'}")


if __name__ == "__main__":
    main()
