**To:** Head of Customer Operations, Kelvin Home Appliances
**Re:** AI replies for the support inbox

**First, please check these are handled.** From the inbox you sent:

- **Burning smell from a microwave** (m11).
- **Missed technician?** Three emails about SR-40112, from a customer who took the day off (m01, m07, m15).
- **Consumer forum threat** on a repeat washing machine leak whose ticket shows closed (m03).
- **A technician reportedly asked for ₹500 cash** and was rude (m20).
- **A cancellation** (m13) and **a fridge repair with nobody assigned** (m04).

**What I built.** A tool that reads the inbox, puts urgent mail at the top, routes the rest, and drafts replies to plain "when is my technician coming?" emails from your ticket export. Your team approves or edits each draft. On your 24 emails: **8 urgent, 8 drafts, 7 others for a person, 1 sales pitch.** It sends nothing. It uses fixed rules, not an AI model yet, and drafts only when it recognises every sentence.

**Where I'd push back**

1. **Don't auto-reply to everything.** Safety, money, complaints and cancellations need a person. A confident wrong answer there costs far more than a slow one.
2. **Don't send everything to a model.** One email contains an Aadhaar number. The tool masks ID and phone numbers (call back from the original email). Please find out why a technician asked for Aadhaar by email.
3. **Not fully automatic by Monday.** A trial where your team approves drafts is realistic. Auto-send needs a live ticket feed (the export goes stale the same day) and a check that the sender owns the ticket. I saw no sender address or customer on either side.
4. **Faster replies won't fix the biggest problem.** 14 of 24 emails are about visits or ticket status. Messaging customers when a visit is booked, delayed or unassigned should stop many of these being written.

**Next**

- **Week 1:** your team uses the review page daily; we count drafts sent unedited and urgent mail the tool missed.
- **Then:** add an AI model to read the wording the rules don't know, tested on a few hundred real emails your team has labelled. On assumed email sizes, model fees would be under $10 a week.
- **Only then:** consider auto-sending visit confirmations, and nothing else.

**What I need from you:** one full week of mail (24 in a day doesn't match 1,800 a week; 11 December was also a Friday, not Thursday), sender addresses, live read access to tickets, and who owns safety escalations.

Expect the tool to draft less on real mail than on this sample: its rules were written against these 24 emails.
