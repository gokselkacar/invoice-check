# Does this invoice match?

I tested ten fixed checks and eight AI models on the same 30 fictional supplier invoices.

![Nine whole cartons and three crushed ones above a bill that charges for all 12. The part for the crushed cartons says $151.01 too much.](page/share.png)

I also turned this case into a one-minute film made with code. [Watch Twelve](https://gokselkacar.github.io/films/twelve/).

[![A pencilled note on a delivery note says 3 cartons crushed. The picture flies into the 3 and comes out in a real yard with nine cartons and three empty places.](page/twelve.webp)](https://gokselkacar.github.io/films/twelve/)

The bakery sent back three crushed cartons. The supplier still billed it for all 12. My ten fixed checks missed the $151.01 overcharge. Seven of the eight AI models caught it by reading the driver's note.

The checks compare each invoice with the order, the delivery note, the bank account on file and the bills already paid. The checks do not read notes or messages.

The bakery, its five suppliers, the 30 invoices, the messages, the prices and the bank digits are fictional. A script makes them from a fixed seed. I ran the fixed checks and tested the eight AI models on these records. Nothing was paid. A person would still have to approve every payment.

**My part.** I direct the AI agents behind this project. The first version tested only the ten fixed checks. I asked for a test with real AI models, both closed and open. Seven of the eight caught the $151.01 overcharge that the checks had missed. I approved the page before it went online.

## What the ten fixed checks found

The checks stopped 15 of 18 wrong invoices, and $5,554.03 of the $5,941.59 those invoices wrongly asked for. Three wrong invoices passed, worth $387.56, because the reason was in a note or a message. The checks also stopped 5 of 11 right invoices.

Each invoice ends in one of three states. The files use the short word in brackets.

- **Passed** (`pay`). The checks found nothing. The invoice waits for a person to approve it.
- **Sent to a person** (`ask`). Someone has to find something out first.
- **Held** (`hold`). The checks found a mismatch, or a bill that looks already paid. If they are right, nobody should pay the invoice as it is.

"Stopped" means held or sent to a person. "Wrong money" is the invoice total minus what the bakery should pay now.

| | Ten checks | Ten checks, then a person for every note |
|---|---|---|
| Passed | 9 of 30 | 1 of 30 |
| Sent to a person | 5 | 13 |
| Held | 16 | 16 |
| Wrong money stopped, more is better | $5,554.03 of $5,941.59 | Depends on the person |
| Wrong money that passed by mistake, less is better | $387.56, on 3 invoices | $0.00 only if the person catches every mistake |
| Right invoices stopped by mistake, fewer is better | 5 of 11 | 10 of 11 |
| Same choice as the answer key | 21 of 30 | 16 of 30 |

In the second column, any invoice that passes the ten checks but has a note or a message goes to a person. I did not test how well a person reads them. `results/score.json` counts that money as stopped, which is an assumption.

18 invoices are wrong and 11 are right. The remaining one has a new bank account that turns out to be real. Someone had to call and ask, so stopping it was right.

The checks made eight mistakes. Five came from unread notes and messages (C07, C15, C27, C01, C21). Three need better checks. A list of box sizes should settle the mugs and the jars (C22, C25). Adding up quantities across invoices should clear the second half of a split order (C11). I have not built either.

## What the eight AI models found

Seven models caught all three mistakes the fixed checks missed. The notes and messages explained the crushed cartons, the missing $85.00 credit and the cheaper napkins billed at full price. Qwen3.5 4B, by far the smallest model, missed the cartons and the credit.

| What I tested | Wrong invoices stopped, of 18 | Right invoices stopped by mistake, of 11 |
|---|---:|---:|
| Ten fixed checks | 15 | 5 |
| Claude Sonnet 5.6 | 18 | 0 |
| Claude Haiku 5.5 | 18 | 3 |
| GPT-6.2 Sol | 18 | 0 |
| GPT-6 Luna | 17 | 2 |
| DeepSeek V4.1 Flash | 18 | 2 |
| GLM 5.3 Flash | 17 | 2 |
| Qwen4 35B | 17 | 4 |
| Qwen3.5 4B | 7 | 2 |

More is better in the first count. Fewer is better in the second. The remaining invoice needed a call to confirm a real change of bank account. It belongs in neither count.

**The tax mistake.** GPT-6 Luna, GLM 5.3 Flash and Qwen4 35B each let one wrong invoice pass. All three missed the same mistake (C24). The tax rate was one point too high. The fixed checks catch it every time.

**When both had to agree.** I used the same answers to see what would happen if an invoice had to pass both the ten fixed checks and one model. With any of the seven larger models, all 18 wrong invoices stopped. So did 5 to 7 of the 11 right ones. With Qwen3.5 4B, two wrong invoices still passed.

**Two right invoices that most models stopped.** The second half of a split order (C11) cost the same as the first. Only the first half had been paid. On another invoice (C02), the supplier had renamed a product. I counted it as right because the product was the same. Stopping it is arguable. The models had a rule that the bakery had to agree in writing to a different product.

### How I tested the models

On 26 December 2026, I ran the first six models in the table online and both Qwen models on my own Mac. I asked each model once per invoice.

Each model got the same papers, including every note and message, and a short list of the bakery's rules. It saw neither the results of the fixed checks nor my answers. It chose `pay`, `ask` or `hold`. I counted `ask` and `hold` as stopped. A person would still have to approve every payment.

I made the 30 fictional invoices hard on purpose. I had an AI helper write the answers, and the rules I gave the models match how those answers were chosen. I used clean text. I did not test scanned papers or notes written to trick the AI. These results come from one run on one day.

## Run the ten fixed checks yourself

You need Python 3.9 or newer. These commands run the fixed checks and build the page. They need no extra software or internet connection. Run them from this folder.

```sh
python3 generator/make_data.py
python3 answers/write_key.py
python3 checks/run_checks.py
python3 answers/score.py
python3 page/build.py
python3 -m unittest discover -s tests -v
```

In order, these lines write the papers, write the answer key, run the checks, compare the results with the key, build the page and run the tests.

You should get the same files that are already here. Open `page/index.html` in a browser. It needs no server. You can switch off each check and open each of the 30 invoices.

To see what one check is worth, leave it out. This does not change the saved results.

```sh
python3 checks/run_checks.py --without R06
```

Compare the list with the full run. R06 compares units. Without it, C08, C22 and C25 also pass. C08 is wrong. The other two are right.

- `data/` has the papers as CSV files. [About the data](data/README.md) explains the columns and the bakery's payment rules.
- `checks/` has the ten checks in `rules.sql`. Each one is a single SELECT with a comment above it.
- `answers/` has the answer key. The checks never read it, and a test makes sure of that. [About the key](answers/README.md) lists the answers someone could dispute.
- `page/` has the page. Edit `template.html`, never `index.html`. `share_image.py` draws the picture above from `share.html`. It is the only script that needs more, Playwright and Google Chrome.

## Check the AI models' saved answers

I saved the eight models' answers in `results/ai/`. See the [scoring rules](answers/ai_rules.md).

To count the results again, run `python3 answers/score_ai.py`.

To see exactly what a model gets for invoice C07, run `python3 checks/ai_read.py --papers C07`. This sends nothing.

To ask a model again, replace `your command` with a command that reads and prints data in JSON format. Replace `NAME` with the name of a file in `results/ai/`, such as `sonnet`, and move that file to another folder first. The command stops if it finds saved answers.

```sh
ASK="your command" python3 checks/ai_read.py NAME
```

You need your own access to the model. This may cost money and may give different answers.

## What it does not prove

- It does not show how often real invoices are wrong. I made the cases hard on purpose, and 30 is a small test.
- I did not test whether the fixed checks or the AI models catch real fraud or save time. I used clean text. I did not test scanned papers or notes written to trick the AI.
- I had an AI helper write both the invoices and the answers. Nobody outside the project has reviewed them. For five invoices a second answer is also fair. If those count too, the checks agree with the key on 23 of 30.
- $2,739.16 of the stopped money is on two invoices, one from a scammer (C06) and one for goods that never came (C23). The checks only noticed a new bank account and a missing delivery note.
- Another $872.93 of the stopped money (C13) is for goods still on the way. The bakery would owe that later, so it is early payment and not a loss.

## Live page

[gokselkacar.github.io/how-i-work/invoice-check](https://gokselkacar.github.io/how-i-work/invoice-check/)
