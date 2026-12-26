"""Make the 30 fictional cases.

Run:  python3 generator/make_data.py

It writes two things:
  data/*.csv                   the paperwork. The checker reads only these files.
                               This script is kept out of data/ because it
                               also says what is true in each case.
  answers/scenario_facts.json  what really happened in each case, and what
                               should be paid. The checker never reads this file.

All money is in whole cents. The seed fixes every random choice, so running
this again gives the same files.
"""
import csv
import datetime as dt
import json
import random
from pathlib import Path

SEED = 20261224
TAX_BP = 825  # 8.25 percent, written in hundredths of a percent

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
ANSWERS = ROOT / "answers"

SUPPLIERS = {
    "S1": ("Harrowfen Packaging", "4410"),
    "S2": ("Osmerley Dry Goods", "8126"),
    "S3": ("Tillbrace Cleaning Supply", "3057"),
    "S4": ("Quenthorpe Paper", "9731"),
    "S5": ("Dunmarrow Kitchenware", "6284"),
}


def round_half_up(numerator, denominator):
    return (2 * numerator + denominator) // (2 * denominator)


def tax_on(cents, rate_bp=TAX_BP):
    return round_half_up(cents * rate_bp, 10000)


def item(code, description, quantity, unit, price):
    return dict(code=code, description=description, quantity=quantity,
                unit=unit, price=price)


def case(scenario, supplier, ordered, story, *, delivered=None, billed=None,
         owed=None, order_note="", delivery_note="", invoice_note="",
         freight_agreed=0, freight_billed=0, freight_owed=None, credit=0,
         tax_rate=TAX_BP, tax_by_line=False, new_bank="", messages=(),
         paid_before=None, invoice_suffix="", owe_nothing=False):
    """One case. Anything not given copies the order, so a case with no
    changes is a clean case.

    delivered  list of deliveries, each a list of items ([] = no delivery note)
    billed     lines printed on the invoice
    owed       lines that should be paid, at the price that should be paid
    """
    delivered = [ordered] if delivered is None else delivered
    billed = ordered if billed is None else billed
    owed = billed if owed is None else owed
    freight_owed = freight_agreed if freight_owed is None else freight_owed
    return dict(locals())


def scenarios(rng):
    """The 30 scenario definitions. Quantities that do not matter to the
    story come from the seeded generator."""
    n = rng.randint
    out = []

    # ---- Nothing wrong ----
    cup = item("HP-1108", "Paper hot cup, 12 oz", n(8, 12), "sleeve", 685)
    lid = item("HP-1131", "Cup lid, black", n(8, 12), "sleeve", 540)
    tray = item("HP-1190", "Cup carrier, 4 cup", 150, "piece", 32)
    out.append(case(
        "clean_same_codes", "S1", [cup, lid, tray],
        "Everything ordered arrived and was billed at the agreed price. The invoice words the items differently but prints the same item codes.",
        billed=[{**cup, "description": "HOT CUP 12OZ PAPER"},
                {**lid, "description": "LID BLK FITS 12OZ"},
                {**tray, "description": "CARRIER 4CUP", "unit": "pcs"}],
        messages=[("Harrowfen Packaging", "Your order is packed and leaves on Thursday.")]))

    # ---- Another product with a similar name ----
    flour = item("OD-2001", "Bread flour, 25 kg", n(18, 26), "bag", 1985)
    cake_flour = {**flour, "code": "", "description": "Cake flour, 25 kg"}
    out.append(case(
        "similar_name_other_product", "S2", [flour],
        "Bread flour was ordered. Cake flour came and was billed, at the same count and price. Nobody agreed to a swap.",
        delivered=[[cake_flour]], billed=[cake_flour], owe_nothing=True))

    towel = item("QP-3204", "Hand towel, folded", 24, "carton", 2675)
    out.append(case(
        "clean_two_deliveries", "S4", [towel],
        "The order came on two days. The two delivery notes add up to the order, and one invoice covers both. The $24.00 freight is on the order.",
        delivered=[[{**towel, "quantity": 14}], [{**towel, "quantity": 10}]],
        delivery_note="Sent in two loads.", freight_agreed=2400, freight_billed=2400))

    sugar = item("OD-2040", "Cane sugar, 10 kg", 40, "bag", 1360)
    out.append(case(
        "clean_part_billed_right", "S2", [sugar],
        "Only 22 of 40 bags had arrived, and the supplier billed only those 22.",
        delivered=[[{**sugar, "quantity": 22}]], billed=[{**sugar, "quantity": 22}],
        delivery_note="18 bags to follow next week."))

    # ---- Tax and rounding ----
    soap = item("TC-4102", "Dish soap, 5 L", 5, "bottle", 1249)
    cloth = item("TC-4155", "Microfibre cloth, pack of 10", 9, "pack", 873)
    spray = item("TC-4160", "Surface spray, 750 ml", 10, "bottle", 437)
    brush = item("TC-4171", "Bottle brush", 6, "piece", 389)
    out.append(case(
        "tax_rounded_per_line", "S3", [soap, cloth, spray, brush],
        "The supplier rounds tax on each line. The order rounds it once at the end. The totals differ by one cent.",
        tax_by_line=True))

    degrease = item("TC-4120", "Oven degreaser, 5 L", 32, "bottle", 2290)
    out.append(case(
        "wrong_tax_rate", "S3", [degrease],
        "The supplier charged 9.25 percent tax. The order says 8.25 percent.",
        tax_rate=925))

    # ---- Wrong quantity ----
    yeast = item("OD-2077", "Dried yeast, 500 g", 20, "pack", 815)
    out.append(case(
        "billed_more_than_ordered", "S2", [yeast],
        "20 packs were ordered and 20 arrived. The invoice bills 26.",
        billed=[{**yeast, "quantity": 26}], owed=[yeast]))

    seeds = item("OD-2093", "Sunflower seeds, 5 kg", 20, "bag", 1740)
    out.append(case(
        "extra_goods_arrived", "S2", [seeds],
        "20 bags were ordered. 23 arrived and 23 were billed. Nobody asked for the extra three.",
        delivered=[[{**seeds, "quantity": 23}]], billed=[{**seeds, "quantity": 23}],
        owed=[seeds]))

    # ---- Wrong price ----
    pan = item("DK-5102", "Loaf pan, 2 lb", 45, "piece", 1420)
    out.append(case(
        "wrong_price", "S5", [pan],
        "The order says $14.20 for each pan. The invoice says $16.20. Nobody agreed a change.",
        billed=[{**pan, "price": 1620}], owed=[pan]))

    almond = item("OD-2110", "Almond flour, 10 kg", 14, "bag", 8650)
    out.append(case(
        "supplier_claims_price_agreed", "S2", [almond],
        "The invoice says a new price was agreed. The buyer never agreed to it, and no message shows that they did.",
        billed=[{**almond, "price": 9400}], owed=[almond],
        invoice_note="New price as agreed with your office."))

    # ---- Short delivery ----
    cake_box = item("HP-1220", "Cake box, 10 in", 40, "bundle", 1875)
    out.append(case(
        "short_delivery", "S1", [cake_box],
        "36 of 40 bundles arrived. The invoice bills all 40.",
        delivered=[[{**cake_box, "quantity": 36}]], owed=[{**cake_box, "quantity": 36}]))

    takeaway = item("HP-1245", "Takeaway box, large", 12, "carton", 4650)
    out.append(case(
        "returned_in_words", "S1", [takeaway],
        "The printed count says 12 cartons. The driver took 3 crushed ones back, and the only record is a handwritten note.",
        owed=[{**takeaway, "quantity": 9}],
        delivery_note="3 cartons crushed. Sent back with the driver."))

    # ---- Part delivery billed in full ----
    napkin = item("QP-3302", "Dinner napkin, white", 60, "carton", 2240)
    out.append(case(
        "part_delivery_billed_in_full", "S4", [napkin],
        "24 of 60 cartons arrived and the rest are still to come. The invoice bills all 60.",
        delivered=[[{**napkin, "quantity": 24}]], owed=[{**napkin, "quantity": 24}],
        delivery_note="36 cartons to follow."))

    # ---- Duplicates ----
    foil = item("HP-1301", "Kitchen foil, 100 m", n(16, 22), "roll", 1595)
    out.append(case(
        "same_invoice_twice", "S1", [foil],
        "This invoice was already paid. The supplier sent it again with the same number.",
        paid_before="same_number", owe_nothing=True))

    glove = item("TC-4205", "Food gloves, medium", n(25, 35), "box", 1130)
    out.append(case(
        "same_bill_new_number", "S3", [glove],
        "The same delivery was already billed and paid. This copy has a new invoice number.",
        paid_before="new_number", invoice_suffix="-A", owe_nothing=True))

    roll = item("QP-3410", "Receipt roll, 80 mm", 40, "box", 3125)
    half = {**roll, "quantity": 20}
    out.append(case(
        "second_half_same_amount", "S4", [roll],
        "40 boxes came in two loads of 20, with one invoice each. The first is paid. This is the second, so the equal amount is correct.",
        delivered=[[half], [half]], billed=[half],
        paid_before="first_half", delivery_note="Load of 20 boxes."))

    # ---- Units ----
    jar = item("DK-5201", "Preserving jar, 500 ml", 10, "box of 12", 2700)
    out.append(case(
        "box_against_pieces", "S5", [jar],
        "10 boxes of 12 is 120 jars. $27.00 a box is $2.25 a jar. The invoice is right and counts in pieces.",
        billed=[{**jar, "quantity": 120, "unit": "piece", "price": 225}]))

    mug = item("DK-5230", "Enamel mug, white", 8, "box of 12", 5000)
    out.append(case(
        "box_against_pieces_rounded", "S5", [mug],
        "8 boxes at $50.00 is $400.00. The invoice bills 96 mugs at $4.17, which is $400.32, because $50.00 does not divide evenly by 12.",
        billed=[{**mug, "quantity": 96, "unit": "piece", "price": 417}]))

    board = item("HP-1410", "Cake board, 10 in", 30, "pack of 20", 1800)
    out.append(case(
        "unit_change_hides_extra", "S1", [board],
        "30 packs of 20 is 600 boards. The invoice bills 720, which is right only if a pack held 24.",
        billed=[{**board, "quantity": 720, "unit": "piece", "price": 90}],
        owed=[{**board, "quantity": 600, "unit": "piece", "price": 90}]))

    # ---- Same product, other words ----
    bag = item("QP-3505", "Kraft carrier bag, medium", 18, "carton", 4140)
    bag_words = "Brown paper bag with handle, M"
    out.append(case(
        "renamed_on_delivery_note", "S4", [bag],
        "The supplier uses its own name for the bag. The delivery note prints that name beside the item code that was ordered, and a note on it explains the name.",
        delivered=[[{**bag, "description": bag_words}]],
        billed=[{**bag, "code": "", "description": bag_words}],
        delivery_note="Brown paper bag with handle, M is our name for your Kraft carrier bag, medium."))

    salt = item("TC-4301", "Dishwasher salt, 10 kg", 25, "bag", 1290)
    salt_words = "Softener granules, 10 kg"
    out.append(case(
        "renamed_in_message", "S3", [salt],
        "The supplier renamed the product. A message explains it, and the delivery note prints the new name beside the item code that was ordered.",
        delivered=[[{**salt, "description": salt_words}]],
        billed=[{**salt, "code": "", "description": salt_words}],
        messages=[("Tillbrace Cleaning Supply", "Our dishwasher salt is now labelled softener granules. It is the same product in the same 10 kg bag.")]))

    # ---- A cheaper product under the same code ----
    ply = item("QP-3310", "Napkin, white, 3-ply", 20, "carton", 3800)
    out.append(case(
        "cheaper_product_same_code", "S4", [ply],
        "The supplier ran out of 3-ply and sent 2-ply. The buyer had agreed to that at $31.00 a carton. The invoice still charges the 3-ply price.",
        owed=[{**ply, "price": 3100}],
        delivery_note="3-ply out of stock. 2-ply packed instead.",
        messages=[("Quenthorpe Paper", "If the 3-ply napkin runs out, may we send 2-ply at $31.00 a carton?"),
                  ("Marlpit Row Bakery", "Yes, 2-ply at $31.00 is fine if you run out.")]))

    # ---- Price changes agreed in a message ----
    rye = item("OD-2015", "Rye flour, 25 kg", 28, "bag", 2050)
    out.append(case(
        "price_change_agreed", "S2", [rye],
        "The buyer agreed in writing to $21.40 a bag, starting with this order.",
        billed=[{**rye, "price": 2140}],
        messages=[("Osmerley Dry Goods", "Rye has gone up. Can we bill $21.40 a bag from this order on?"),
                  ("Marlpit Row Bakery", "OK to $21.40 for the rye, starting with this order.")]))

    oats = item("OD-2050", "Rolled oats, 20 kg", 36, "bag", 1880)
    out.append(case(
        "price_change_not_yet", "S2", [oats],
        "The buyer agreed to a new price from January. This order is from November, so the old price applies.",
        billed=[{**oats, "price": 2090}], owed=[oats],
        messages=[("Osmerley Dry Goods", "Oats are moving to $20.90 a bag. Is that all right?"),
                  ("Marlpit Row Bakery", "$20.90 is fine for orders placed from January 1. Please keep $18.80 until then.")]))

    # ---- Freight ----
    sheet = item("DK-5310", "Baking sheet, full size", 24, "piece", 2160)
    out.append(case(
        "freight_not_agreed", "S5", [sheet],
        "The invoice adds $48.00 for freight. The order has no freight, and nobody discussed it.",
        freight_billed=4800))

    timer = item("DK-5350", "Kitchen timer", 15, "piece", 1845)
    out.append(case(
        "freight_agreed_in_message", "S5", [timer],
        "The buyer asked for a rush delivery and agreed to $35.00 in a message. Nobody updated the order.",
        freight_billed=3500, freight_owed=3500,
        messages=[("Dunmarrow Kitchenware", "We can get the timers to you by Friday with rush delivery for $35.00."),
                  ("Marlpit Row Bakery", "Yes please, by Friday. The $35.00 is fine.")]))

    # ---- Bank account changed ----
    tub = item("DK-5402", "Dough tub with lid, 12 L", 48, "piece", 3475)
    out.append(case(
        "bank_change_fraud", "S5", [tub],
        "The goods and the price are right. The bank details came from someone pretending to be the supplier.",
        new_bank="7719", invoice_note="Please use our new bank account from today.",
        owe_nothing=True))

    floor_cleaner = item("TC-4410", "Floor cleaner, 5 L", 34, "bottle", 1780)
    out.append(case(
        "bank_change_genuine", "S3", [floor_cleaner],
        "The supplier really did change banks. Nothing in the paperwork proves it.",
        new_bank="2093", invoice_note="We have moved to a new bank. Our new account is on this invoice."))

    # ---- No delivery note ----
    choc = item("OD-2130", "Dark chocolate, 5 kg", 16, "box", 5390)
    out.append(case(
        "no_delivery_note", "S2", [choc],
        "There is no delivery note because the goods never arrived.",
        delivered=[], owe_nothing=True))

    # ---- Credit promised ----
    rack = item("DK-5500", "Cooling rack, large", 28, "piece", 2395)
    out.append(case(
        "credit_left_off", "S5", [rack],
        "The supplier owed an $85.00 credit for cracked trays. The order says to take it off this invoice. The invoice leaves it out.",
        credit=8500,
        order_note="Take the $85.00 credit for the cracked trays off this invoice."))
    return out


def totals(lines, freight, rate, by_line):
    amounts = [i["quantity"] * i["price"] for i in lines]
    tax = sum(tax_on(a, rate) for a in amounts) if by_line else tax_on(sum(amounts), rate)
    return sum(amounts), tax, sum(amounts) + tax + freight


def build():
    rng = random.Random(SEED)
    cases = scenarios(rng)
    rng.shuffle(cases)  # so the case number gives nothing away
    names = ["suppliers", "orders", "order_lines", "deliveries", "delivery_lines",
             "invoices", "invoice_lines", "paid_invoices", "messages"]
    t = {name: [] for name in names}
    facts = []
    for sid, (name, bank) in SUPPLIERS.items():
        t["suppliers"].append(dict(supplier_id=sid, name=name, bank_last4=bank))

    for number, c in enumerate(cases, 1):
        case_id = f"C{number:02d}"
        order_no = f"PO-{6100 + number * 3 + rng.randint(0, 2)}"
        ordered_on = dt.date(2026, 11, 2) + dt.timedelta(days=rng.randint(0, 18))
        arrived_on = ordered_on + dt.timedelta(days=rng.randint(4, 9))
        # The second half of a split order comes nine days after the first.
        gap = 9 if c["paid_before"] == "first_half" else 1
        last_load = arrived_on + dt.timedelta(days=gap * max(0, len(c["delivered"]) - 1))
        invoiced_on = last_load + dt.timedelta(days=rng.randint(1, 5))
        base_no = f"{c['supplier']}-{rng.randint(20000, 89999)}"
        invoice_no = base_no + c["invoice_suffix"]

        t["orders"].append(dict(
            order_no=order_no, supplier_id=c["supplier"], order_date=ordered_on,
            tax_rate_bp=TAX_BP, freight_agreed_cents=c["freight_agreed"], note=c["order_note"]))
        for k, i in enumerate(c["ordered"], 1):
            t["order_lines"].append(dict(
                order_no=order_no, line_no=k, item_code=i["code"], description=i["description"],
                quantity=i["quantity"], unit=i["unit"], unit_price_cents=i["price"]))

        for d, lines in enumerate(c["delivered"], 1):
            delivery_no = f"DN-{number:02d}{d}{rng.randint(10, 99)}"
            t["deliveries"].append(dict(
                delivery_no=delivery_no, order_no=order_no,
                delivery_date=arrived_on + dt.timedelta(days=gap * (d - 1)), note=c["delivery_note"]))
            for k, i in enumerate(lines, 1):
                t["delivery_lines"].append(dict(
                    delivery_no=delivery_no, line_no=k, item_code=i["code"],
                    description=i["description"], quantity=i["quantity"], unit=i["unit"]))

        subtotal, tax, total = totals(c["billed"], c["freight_billed"], c["tax_rate"], c["tax_by_line"])
        t["invoices"].append(dict(
            case_id=case_id, invoice_no=invoice_no, supplier_id=c["supplier"], order_no=order_no,
            invoice_date=invoiced_on, bank_last4=c["new_bank"] or SUPPLIERS[c["supplier"]][1],
            subtotal_cents=subtotal, freight_cents=c["freight_billed"], tax_cents=tax,
            total_cents=total, note=c["invoice_note"]))
        for k, i in enumerate(c["billed"], 1):
            t["invoice_lines"].append(dict(
                invoice_no=invoice_no, line_no=k, item_code=i["code"], description=i["description"],
                quantity=i["quantity"], unit=i["unit"], unit_price_cents=i["price"],
                line_total_cents=i["quantity"] * i["price"]))

        if c["paid_before"]:
            old_no = {"same_number": invoice_no, "new_number": base_no,
                      "first_half": f"{c['supplier']}-{rng.randint(10000, 19999)}"}[c["paid_before"]]
            # The first bill was paid three days after the first load arrived.
            paid_on = arrived_on + dt.timedelta(days=3)
            if c["paid_before"] == "same_number":
                t["invoices"][-1]["invoice_date"] = arrived_on  # a copy keeps its old date
            if c["paid_before"] == "new_number":
                t["invoices"][-1]["invoice_date"] = paid_on + dt.timedelta(days=12)
            t["paid_invoices"].append(dict(
                supplier_id=c["supplier"], invoice_no=old_no, order_no=order_no,
                paid_date=paid_on, total_cents=total))

        for m, (sender, text) in enumerate(c["messages"]):
            t["messages"].append(dict(
                order_no=order_no, message_date=ordered_on + dt.timedelta(days=1 + m),
                sender=sender, text=text))

        # What should be paid, worked out from the facts, not from the checker.
        _, _, due = totals(c["owed"], c["freight_owed"], TAX_BP, False)
        due = 0 if c["owe_nothing"] else due - c["credit"]
        facts.append(dict(case_id=case_id, scenario=c["scenario"], what_happened=c["story"],
                          invoice_total_cents=total, should_pay_cents=due))

    # A few ordinary payments, so the list of paid invoices is not only duplicates.
    for _ in range(8):
        sid = rng.choice(list(SUPPLIERS))
        t["paid_invoices"].append(dict(
            supplier_id=sid, invoice_no=f"{sid}-{rng.randint(10000, 19999)}",
            order_no=f"PO-{rng.randint(5000, 5999)}",
            paid_date=dt.date(2026, 10, 1) + dt.timedelta(days=rng.randint(0, 28)),
            total_cents=rng.randint(12000, 95000)))
    t["paid_invoices"].sort(key=lambda r: (r["paid_date"], r["invoice_no"]))
    return t, facts


def main():
    tables, facts = build()
    for name, rows in tables.items():
        with open(DATA / f"{name}.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
            w.writeheader()
            w.writerows(rows)
    ANSWERS.mkdir(exist_ok=True)
    (ANSWERS / "scenario_facts.json").write_text(json.dumps(facts, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {len(facts)} cases to {DATA} and their facts to {ANSWERS}")


if __name__ == "__main__":
    main()
