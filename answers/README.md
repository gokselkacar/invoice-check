# The answer key

For each of the 30 fictional invoices, the answer key records whether to pay, hold or ask a person to investigate. The checker never reads this folder. A test runs it with a separate copy of the data and no answer key, then checks that the result is unchanged.

- `scenario_facts.json` says what happened in each case and what should be paid. `generator/make_data.py` writes it from the scenario definitions.
- `write_key.py` holds the decision and the reason for each scenario, written by an AI helper. It writes `answer_key.json`.
- `score.py` compares the key with both saved results, `baseline.json` and `notes_to_a_person.json`.

- **Pay** means the invoice meets the bakery's payment rules.
- **Hold** means the paperwork shows a mistake the supplier must correct.
- **Ask** means a person needs more information before deciding.

I calculate **wrong dollars** by subtracting what the bakery should pay now from the invoice total. If the checker says **Hold** or **Ask**, I count that difference as stopped. If it says **Pay**, I count the difference as money that got through by mistake. These are simulated amounts. No money changes hands, and a person would still have to approve every payment.

## Cases someone could dispute

| Case | My answer | Other fair answer | Why it is close |
|---|---|---|---|
| C05, cake flour instead of bread flour | Hold | Ask | The bakery may want to keep the flour. I hold because the supplier sent a different product and has to put it right first. |
| C16, freight nobody agreed | Ask | Hold | The bakery has no rule for small freight charges. A person may accept it. |
| C17, only the supplier says the price was agreed | Hold | Ask | Someone could ask the office first. I hold because the order is the last price in writing. |
| C18, three extra bags | Ask | Hold | The bill is higher than the order, but the bags are in the building. Keeping them is a buying decision. |
| C22, mugs at $4.17 | Pay | Hold | Rounding adds 35 cents. The bakery accepts up to $1.00. |

## How I scored the bank changes, missing delivery and pack size

- **C12, a real bank change.** No money was at risk, but the papers look like the scam in C06. Asking is right for both. I do not count C12 as a good invoice stopped by mistake.
- **C06, the scam, and C23, the missing delivery.** The paperwork gives a person reason to investigate. Only the fictional scenarios establish that the money should not be paid. I include the combined $2,739.16 in the amount stopped and show it separately so readers can see how much depends on those facts.
- **C08, a pack of 20 billed as 24.** The rules hold it because the units differ. They do not notice the 120 extra boards. It counts as a correct hold for a weak reason.

An AI helper wrote both the cases and the answer key. Nobody outside the project has reviewed them yet.
