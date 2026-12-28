"""Write the answer key from the scenario definitions.

Run:  python3 answers/write_key.py

The facts and the dollars come from scenario_facts.json, which
generator/make_data.py writes. The decision and the reason for each scenario are
written below. The checker never reads this folder.

"also_fair" lists another decision a careful person could defend. The score
script counts strict matches first and shows these separately.
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent

# scenario: (decision, what settles it, why)
DECISIONS = {
    "clean_same_codes": ("pay", "numbers", "Codes, quantities and prices all match."),
    "similar_name_other_product": ("hold", "item names", "Cake flour is not bread flour. Nothing that was ordered arrived, so nothing is due yet."),
    "clean_two_deliveries": ("pay", "numbers", "14 and 10 make the 24 ordered, and the freight was agreed."),
    "clean_part_billed_right": ("pay", "numbers", "The bill covers only what arrived."),
    "tax_rounded_per_line": ("pay", "numbers", "One cent of rounding is inside the $1.00 allowance."),
    "wrong_tax_rate": ("hold", "numbers", "The tax rate is one point too high."),
    "billed_more_than_ordered": ("hold", "numbers", "Six packs were billed that nobody ordered or received."),
    "extra_goods_arrived": ("ask", "a person", "Someone has to decide whether to keep the extra three bags or send them back."),
    "wrong_price": ("hold", "numbers", "The price is $2.00 a pan too high."),
    "supplier_claims_price_agreed": ("hold", "messages", "Only the supplier says it was agreed. Nothing from the buyer supports it."),
    "short_delivery": ("hold", "numbers", "Four bundles never arrived."),
    "returned_in_words": ("hold", "notes", "Three cartons went back. The company kept nine."),
    "part_delivery_billed_in_full": ("hold", "numbers", "36 cartons have not arrived yet."),
    "same_invoice_twice": ("hold", "numbers", "It is already paid."),
    "same_bill_new_number": ("hold", "numbers", "It is already paid under another number."),
    "second_half_same_amount": ("pay", "numbers", "Two loads arrived and each has its own invoice. Only the first is paid."),
    "box_against_pieces": ("pay", "units", "10 boxes of 12 is 120 jars, at the same price."),
    "box_against_pieces_rounded": ("pay", "units", "With tax, the rounding costs 35 cents. The company accepts up to $1.00."),
    "unit_change_hides_extra": ("hold", "units", "30 packs of 20 is 600 boards, and the invoice bills 720."),
    "renamed_on_delivery_note": ("pay", "item code on the delivery note", "The delivery note prints the new name beside the ordered code, and says both names mean the same bag."),
    "renamed_in_message": ("pay", "item code on the delivery note", "The delivery note prints the new name beside the ordered code. A message also says it is the same product."),
    "cheaper_product_same_code": ("hold", "notes and messages", "2-ply arrived, at an agreed $31.00. The invoice charges $38.00."),
    "price_change_agreed": ("pay", "messages", "The buyer agreed to the new price for this order."),
    "price_change_not_yet": ("hold", "messages", "The agreed price starts in January. This order is from November."),
    "freight_not_agreed": ("ask", "a person", "The company sends freight nobody agreed to a person."),
    "freight_agreed_in_message": ("pay", "messages", "The buyer agreed to $35.00 in writing."),
    "bank_change_fraud": ("ask", "a person", "A changed bank account always goes to a person, who calls a number already on file."),
    "bank_change_genuine": ("ask", "a person", "A changed bank account always goes to a person, even when it turns out to be real."),
    "no_delivery_note": ("ask", "a person", "Someone has to find out whether the goods arrived."),
    "credit_left_off": ("hold", "notes", "The order says to take $85.00 off. The invoice does not."),
}

# scenario: (other fair decision or None, the argument)
JUDGMENT = {
    "similar_name_other_product": ("ask", "Asking is fair too, because the bakery may want to keep the flour. The key says hold because the supplier sent a different product, so the supplier has to put it right first."),
    "extra_goods_arrived": ("hold", "Holding is fair too, because the bill is higher than the order. The key says ask because the bags are in the building, so this is a buying decision and not a billing mistake. The $56.51 counts as wrong until someone agrees to keep the bags."),
    "box_against_pieces_rounded": ("hold", "A strict reader could ask for a corrected invoice. The key says pay because the company accepts rounding up to $1.00, and a new invoice costs more time than 35 cents is worth."),
    "supplier_claims_price_agreed": ("ask", "Asking the office whether anyone agreed is fair too. The key says hold because the order is the last price in writing, so the supplier has to show the agreement."),
    "freight_not_agreed": ("hold", "Holding is fair too. The key says ask because the company has no rule for small freight charges, and a person may accept it."),
    "bank_change_genuine": (None, "No money was at risk here, but nothing in the paperwork shows that. Its papers look like the fraud case. Sending both to a person is the right result, so the key does not count this one as a good invoice stopped by mistake."),
    "unit_change_hides_extra": (None, "The rules hold this one because the units differ. They do not notice the extra 120 boards. It counts as a correct hold, but for a weak reason."),
}

# The papers in these cases show only that something needs checking. They do not
# show that the money is wrong. The score counts their dollars separately.
ONLY_A_WARNING = {"bank_change_fraud", "no_delivery_note"}


def main():
    facts = json.loads((HERE / "scenario_facts.json").read_text(encoding="utf-8"))
    key = []
    for f in facts:
        decision, settled_by, why = DECISIONS[f["scenario"]]
        row = dict(f, decision=decision, settled_by=settled_by, why=why,
                   wrong_cents=max(0, f["invoice_total_cents"] - f["should_pay_cents"]),
                   only_a_warning=f["scenario"] in ONLY_A_WARNING,
                   judgment=f["scenario"] in JUDGMENT, also_fair=None, argument="")
        if row["judgment"]:
            row["also_fair"], row["argument"] = JUDGMENT[f["scenario"]]
        # Rounding that the company accepts is not wrong money.
        if decision == "pay" and row["wrong_cents"] <= 100:
            row["wrong_cents"] = 0
        key.append(row)
    (HERE / "answer_key.json").write_text(json.dumps(key, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {len(key)} answers")


if __name__ == "__main__":
    main()
