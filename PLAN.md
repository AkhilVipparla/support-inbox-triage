# How this was planned

Built with Claude Code (in place of Codex). A separate Claude agent, given only the data file and the brief, proposed the first plan. It was then challenged before any code was written.

## Its plan, in short

One job: draft visit-status replies for approval, route everything else with a reason. Python standard library, no model. Mask ID numbers first. Check "hard hold" keywords, then draft if the email is a status question with one ticket that is scheduled and not yet under way. Output a markdown review file and JSON.

It was a good plan. The masking, the "nothing is sent" rule, never guessing ticket numbers and most of the pushback are kept.

## What was changed

| Proposed | Changed to | Why |
|---|---|---|
| Keyword holds, then draft anything that is a status question | Draft only if **every sentence** is recognised | A keyword list fails open: danger worded a new way, next to a status question, would be drafted |
| Draft m01 (visit due that day), superseded later | Never draft for a same-day visit | A 07:00 export cannot say whether the technician is coming |
| Process in order, using only earlier mail | A second pass over the whole batch | A later cancel or complaint must withdraw an earlier draft |
| Markdown review file | HTML page with approve, edit, comment, download | The team has to be able to correct it |

## What checking the output then found

- m14's clarifying draft was missing: a comma-joined phrase was not on the allowlist.
- A 16-digit card number was only partly masked.
- The Hinglish draft said "2 PM and 5 PM".
- Any email containing "show you how" was filed as a sales pitch needing no reply. A customer could have been dropped.

The first was seen in the run output, the next two were caught by tests, the last by reading the rules against the results. The last three now have tests.
