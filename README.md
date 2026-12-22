# Support inbox triage with approve-to-send drafts

```
python triage.py
```

Python 3.11, no packages, no API key, no network. It reads `data/client-inbox.json` (all invented) and writes:

| File | What it is |
|---|---|
| [out/summary.md](out/summary.md) | All 24 emails: priority, queue, reason, and the drafts |
| `out/review.html` | Open in a browser to approve, edit, comment and download decisions |
| `out/results.json` | The same, for machines |

- **[NOTE.md](NOTE.md): the note to the client**
- [PLAN.md](PLAN.md): the first plan, what was pushed back on, and what checking found

## How it decides

1. Masks Aadhaar, phone, email and long numbers before anything else reads the text.
2. Keyword rules pick the queue and urgency for safety, legal, conduct, cancellation, ID documents, refunds, supplier and sales mail.
3. A draft is written only if **all** of these hold: exactly one complete ticket number; it is in the export; status `scheduled`; the visit is after the day the email arrived; and every sentence, and the subject, is on a short allowlist.
4. Nothing else on the same ticket is waiting for a person.

The one exception drafts a request for the full ticket number when it is incomplete (m14). Draft wording is fixed; dates and slots are copied from the export.

The keyword rules choose *where* an email goes. The allowlist decides *whether it may be drafted*. So a missed keyword leaves an email in an ordinary human queue, not answered wrongly.

## Tests

```
python -m unittest discover -s tests
```

They concentrate on an email getting a draft when it should not: extra sentences (including wording no rule knows) added to every drafted email, unknown or truncated tickets, same-day and past visits, a later cancellation, customer mail filed as needing no reply, ID numbers reaching an output file, and HTML in an email reaching the review page.

## Limits

- Rules and allowlist were written against these 24 emails. The share drafted here (8 of 24) is not a forecast.
- **A safety email worded in an unknown way sits in the normal queue, not the urgent one.** This is the biggest gap. Until measured, someone should still read the whole normal queue the same day.
- Masking is pattern-based. It will not catch names, addresses or other ID formats.
- No sender addresses, so no identity check and no real threading. Related mail is matched by ticket number only.
- The review page keeps decisions in that browser only, until downloaded. Nothing reads the download back yet.

## Review and trust

Each card shows the email, the ticket facts used, and why it was routed. The team records approve or reject, or right or wrong queue, plus a comment. Track per week: drafts approved unedited, wrong queues, and urgent mail found in the normal queue. Each miss becomes a test.

## At 1,800 emails a week

Needed: a mailbox connector, a live ticket lookup, sender-to-ticket matching, a shared queue with login and audit log in place of the HTML file, access control and retention for ID documents, and an alert if the inbox or ticket feed stops.

Rules alone cost only the small server they run on. For a model reading every email, assuming 1,000 input and 200 output tokens each (not measured):

| Model | Per week | With batch discount |
|---|---|---|
| Claude Haiku 5.5 | about $0.36 | about $0.18 |
| Claude Sonnet 5.6 | about $7.20 | about $3.60 |

Prices from [Anthropic's pricing page](https://platform.claude.com/docs/en/about-claude/pricing), checked while building. Batch replies can be slow, so urgent triage should not use it. Staff review time and hosting will cost far more than the model.

## One thing I'd change

Add a model as a second reader of the masked text, **allowed only to make an outcome more cautious**: raise urgency or withdraw a draft. It addresses the biggest gap above without letting a model decide what gets answered. I left it out because there is no labelled mail to measure it against.

## Not done

No screen recording.
