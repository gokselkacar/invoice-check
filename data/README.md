# The data

I created 30 fictional invoices to test whether a checker could spot problems in the paperwork before payment. Marlpit Row Bakery and its five suppliers are fictional. Before using each name, I searched the web and found no company with that name. A quick search is not a trademark check.

`generator/make_data.py` uses a fixed starting number (seed 20261224) to generate the same CSV files every time. I keep the script separate because it also defines what happened in each case. This folder contains only the paperwork. The script puts the cases in random order so the case numbers give nothing away.

| File | One row is |
|---|---|
| `suppliers.csv` | a supplier, with the last four digits of the bank account on file |
| `orders.csv`, `order_lines.csv` | what the bakery ordered, at what price |
| `deliveries.csv`, `delivery_lines.csv` | what arrived, with any note |
| `invoices.csv`, `invoice_lines.csv` | what the supplier billed |
| `paid_invoices.csv` | a bill the bakery already paid |
| `messages.csv` | a message between the bakery and a supplier |

Money is in whole cents, so 27.00 dollars is 2700. `tax_rate_bp` is the tax rate in hundredths of a percent, so 825 is 8.25 percent. Freight is not taxed.

## The bakery's payment rules

1. Pay only for what was ordered, delivered and agreed.
2. A price in writing from the buyer counts. A supplier's claim on its own does not.
3. Accept a rounding difference of $1.00 or less on one invoice.
4. Ask a person to investigate if the bakery did not agree to a freight charge, a delivery note is missing or a bank account has changed.
5. A person approves every payment.

## What makes it hard

Some facts are only in notes or messages. Some papers count in boxes and others in pieces. Two suppliers use another name for the same product, and one bills a different product with a similar name. Two cases have a new bank account and look alike in the papers, but one is a scam.

Only 11 of the 30 fictional invoices are in order. I expect most real invoices are, so this test cannot tell you how often problems occur in practice.
