# How I score the AI test

Written on 26 December 2026, before any model saw an invoice.

- **Models.** Two Claude models, two GPT models, DeepSeek and GLM online. Two Qwen models on my Mac. Each reads each invoice once.
- **What a model gets.** The invoice, the order, the delivery notes, the supplier's bank digits on file, the supplier's paid invoices, and every note and message. Also the bakery's rules, in `checks/ai_read.py`. It does not see what the ten checks found, the answer key or the case names.
- **What it answers.** Pay, ask or hold, and a short reason.
- **Three ways to work.** I compute the last two from the same saved answers, without asking again.
  1. The AI alone.
  2. The AI, with two fixed checks it cannot overrule: a new bank account and a missing delivery note always go to a person.
  3. Both must agree. An invoice passes only if the ten checks and the AI both pass it. Otherwise it is stopped.
- **Counts.** The same as for the ten checks: wrong invoices stopped, of 18. Right invoices stopped by mistake, of 11. Wrong money that passed. Same choice as the answer key, of 30. For the five cases someone could dispute, I also count the other fair answer, apart.
- **A failed answer** is one that is missing, cut off or in the wrong form. It counts as "ask", because a person would have to look. I list it. I do not ask again.
