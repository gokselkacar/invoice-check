-- The ten plain rules. No AI.
--
-- Each rule is one SELECT. It returns the invoices that break the rule.
-- run_checks.py loads the CSV files into a small database in memory and
-- runs these one by one. You can read a rule without reading the Python.
--
-- "ask"  means a person has to find something out before anyone can decide.
-- "hold" means the papers disagree, so do not pay this invoice as it is.
-- An invoice that breaks no rule is marked "pay". A person still approves it.
--
-- The rules read numbers, codes, units and descriptions.
-- They do not read notes or messages. That is on purpose: this file shows how
-- far plain rules go on their own. notes_to_a_person.sql is the simplest thing
-- to do about the notes without AI.

-- SETUP matched_lines
-- Put each invoice line beside the order line for the same item. Two lines are
-- the same item when one of these is true:
--   1. the item codes are equal
--   2. the descriptions are equal word for word
--   3. the delivery note prints the invoice's description beside the item code
--      that was ordered. This catches a supplier's own name for a product.
-- The unit_words table treats "pcs" and "piece" as equal.
CREATE VIEW matched_lines AS
SELECT i.case_id, i.order_no, il.line_no,
       il.description AS invoice_words, ol.description AS order_words,
       il.quantity AS billed_quantity, ol.quantity AS ordered_quantity,
       il.unit_price_cents AS billed_price, ol.unit_price_cents AS ordered_price,
       il.unit AS invoice_unit, ol.unit AS order_unit,
       ol.item_code AS item_code,
       COALESCE(iu.same_as, il.unit) = COALESCE(ou.same_as, ol.unit) AS same_unit
FROM invoices i
JOIN invoice_lines il ON il.invoice_no = i.invoice_no
LEFT JOIN order_lines ol
       ON ol.order_no = i.order_no
      AND (ol.item_code = il.item_code
           OR LOWER(TRIM(ol.description)) = LOWER(TRIM(il.description))
           OR EXISTS (SELECT 1
                      FROM deliveries d
                      JOIN delivery_lines dl ON dl.delivery_no = d.delivery_no
                      WHERE d.order_no = i.order_no
                        AND dl.item_code = ol.item_code
                        AND LOWER(TRIM(dl.description)) = LOWER(TRIM(il.description))))
LEFT JOIN unit_words iu ON iu.word = il.unit
LEFT JOIN unit_words ou ON ou.word = ol.unit;

-- RULE R01 | ask | The bank account is not the one on file
SELECT i.case_id,
       'Account ending ' || i.bank_last4 || ' on the invoice, '
       || s.bank_last4 || ' on file' AS detail
FROM invoices i
JOIN suppliers s ON s.supplier_id = i.supplier_id
WHERE i.bank_last4 <> s.bank_last4;

-- RULE R02 | ask | There is no delivery note
SELECT i.case_id, 'No delivery note for ' || i.order_no AS detail
FROM invoices i
LEFT JOIN deliveries d ON d.order_no = i.order_no
WHERE d.delivery_no IS NULL;

-- RULE R03 | ask | Freight is more than the order allows
SELECT i.case_id,
       'Freight ' || dollars(i.freight_cents) || ' billed, '
       || dollars(o.freight_agreed_cents) || ' on the order' AS detail
FROM invoices i
JOIN orders o ON o.order_no = i.order_no
WHERE i.freight_cents > o.freight_agreed_cents;

-- RULE R04 | hold | It looks like an invoice that was already paid
-- Same supplier and same number, or same order and same total.
SELECT i.case_id,
       'Paid invoice ' || p.invoice_no || ' has the same '
       || CASE WHEN p.invoice_no = i.invoice_no THEN 'number' ELSE 'order and total' END AS detail
FROM invoices i
JOIN paid_invoices p
  ON p.supplier_id = i.supplier_id
 AND (p.invoice_no = i.invoice_no
      OR (p.order_no = i.order_no AND p.total_cents = i.total_cents));

-- RULE R05 | hold | An item on the invoice is not on the order
SELECT case_id, '"' || invoice_words || '" is not on the order' AS detail
FROM matched_lines
WHERE order_words IS NULL;

-- RULE R06 | hold | The invoice counts in a different unit
SELECT case_id,
       ordered_quantity || ' x ' || order_unit || ' ordered, '
       || billed_quantity || ' x ' || invoice_unit || ' billed' AS detail
FROM matched_lines
WHERE order_words IS NOT NULL AND NOT same_unit;

-- RULE R07 | hold | The price is not the price on the order
SELECT case_id,
       dollars(billed_price) || ' billed, ' || dollars(ordered_price) || ' ordered' AS detail
FROM matched_lines
WHERE same_unit AND billed_price <> ordered_price;

-- RULE R08 | hold | The invoice bills more than was ordered
SELECT case_id, billed_quantity || ' billed, ' || ordered_quantity || ' ordered' AS detail
FROM matched_lines
WHERE same_unit AND billed_quantity > ordered_quantity;

-- RULE R09 | hold | The invoice bills more than was delivered
-- Adds up every delivery note for the order. R02 covers a missing note.
SELECT m.case_id, m.billed_quantity || ' billed, ' || SUM(dl.quantity) || ' delivered' AS detail
FROM matched_lines m
JOIN deliveries d ON d.order_no = m.order_no
JOIN delivery_lines dl ON dl.delivery_no = d.delivery_no AND dl.item_code = m.item_code
WHERE m.same_unit
GROUP BY m.case_id, m.line_no, m.billed_quantity
HAVING m.billed_quantity > SUM(dl.quantity);

-- RULE R10 | hold | The total does not add up
-- Works out the total again with the tax rate on the order. A difference of
-- $1.00 or less is accepted as rounding.
SELECT case_id,
       dollars(total_cents) || ' billed, ' || dollars(expected_cents) || ' expected' AS detail
FROM (
    SELECT i.case_id, i.total_cents,
           SUM(il.quantity * il.unit_price_cents)
           + (SUM(il.quantity * il.unit_price_cents) * o.tax_rate_bp + 5000) / 10000
           + i.freight_cents AS expected_cents
    FROM invoices i
    JOIN invoice_lines il ON il.invoice_no = i.invoice_no
    JOIN orders o ON o.order_no = i.order_no
    GROUP BY i.case_id
)
WHERE ABS(total_cents - expected_cents) > 100;
