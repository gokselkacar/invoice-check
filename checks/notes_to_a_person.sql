-- A second way to work, still with no AI.
--
-- Run the ten rules first. If they would pay an invoice, but there is a note or
-- a message about the order, send it to a person to read. This only looks at
-- whether there is any text. It does not know what the text says.
SELECT i.case_id, 'There is a note on the order' AS detail
FROM invoices i JOIN orders o ON o.order_no = i.order_no
WHERE o.note <> ''
UNION
SELECT i.case_id, 'There is a note on the delivery note'
FROM invoices i JOIN deliveries d ON d.order_no = i.order_no
WHERE d.note <> ''
UNION
SELECT i.case_id, 'There is a note on the invoice'
FROM invoices i
WHERE i.note <> ''
UNION
SELECT i.case_id, 'There is a message about the order'
FROM invoices i JOIN messages m ON m.order_no = i.order_no;
