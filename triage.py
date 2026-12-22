"""Sort a support inbox and draft replies to plain "when is my visit?" emails.

Nothing is ever sent. Every draft waits for a person to approve it.

    python triage.py                      # sample data -> out/
    python triage.py inbox.json -o dir
"""
import argparse
import json
import re
from collections import Counter
from datetime import date, datetime
from pathlib import Path

from review_page import render_page

HERE = Path(__file__).parent

# --- 1. Remove personal numbers before anything else reads the text ----------

REDACTIONS = [
    # Order matters: the specific shapes first, then any other long number.
    ("[AADHAAR REMOVED]", re.compile(r"(?<!\d)(?<!\d[ .-])\d{4}[ .-]?\d{4}[ .-]?\d{4}(?![ .-]?\d)")),
    ("[PHONE REMOVED]", re.compile(r"(?<!\d)(?:\+?91[ .-]?)?[6-9]\d{4}[ .-]?\d{5}(?!\d)")),
    ("[EMAIL REMOVED]", re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")),
    ("[NUMBER REMOVED]", re.compile(r"(?<!\d)\d(?:[ .-]?\d){9,}(?!\d)")),
]


def redact(text):
    for label, pattern in REDACTIONS:
        text = pattern.sub(label, text)
    return text


# --- 2. Reasons a person must handle an email --------------------------------
# These only decide WHICH queue and how urgent. They are not what keeps a risky
# email from getting a draft: the allowlist in section 3 does that.

URGENT, NORMAL, NO_REPLY = "urgent", "normal", "no reply"
RANK = {URGENT: 0, NORMAL: 1, NO_REPLY: 2}

RULES = [
    # (pattern, priority, queue, what the reviewer should do)
    (r"burn|smoke|spark|electric shock|caught fire|gas leak", URGENT, "Safety",
     "Possible electrical hazard. Phone now; tell them to keep it unplugged."),
    (r"consumer (forum|court)|legal|lawyer|third visit|leaking again", URGENT, "Escalation",
     "Repeat failure or legal threat. Senior person to phone."),
    (r"\brude\b|extra in cash|bribe|misbehav", URGENT, "Conduct complaint",
     "Possible staff misconduct or cash demand. Supervisor to investigate."),
    (r"\bcancel", URGENT, "Cancellation",
     "Cancel in the field-service system, then confirm. Check the sender owns the ticket."),
    (r"aadhaar", NORMAL, "Documents (sensitive)",
     "Contains an ID number. Restrict access, and check why a technician asked for it."),
    (r"refund", NORMAL, "Refunds",
     "No order or payment data here. Finance to check and reply."),
    (r"invoice .*(overdue|reminder)|arrange payment", NORMAL, "Accounts payable",
     "Supplier, not a customer. Forward to accounts; verify before paying."),
    (r"(?s)\bplatform used by\b.*\bbrands\b", NO_REPLY, "Sales pitch",
     "Looks like a sales pitch. No reply needed."),
    (r"book (an )?installation", NORMAL, "New bookings",
     "New installation request. Service desk to book it."),
]

TICKET = re.compile(r"\bsr[ -]?(\d+)\b", re.IGNORECASE)


def ticket_numbers(text):
    """Return (complete ids, malformed ids). A complete id has exactly 5 digits."""
    found = TICKET.findall(text)
    full = sorted({f"SR-{d}" for d in found if len(d) == 5})
    partial = sorted({f"SR-{d}" for d in found if len(d) != 5})
    return full, partial


# --- 3. The allowlist: what counts as "only asking about a visit" ------------
# EVERY sentence of the email must match one of these in full. Anything we do not
# recognise sends the email to a person, so new wording fails safe.

SUBJECTS = [
    r"status( please| update needed| of my service request)?",
    r"(service request( status)?|service date|technician visit)",
    r"when will my service happen",
]
QUESTIONS = [
    r"(ticket )?TKT( status)?( please)?( booked on (mon|tues|wednes|thurs|fri|satur|sun)day)?",
    r"(hi )?TKT( any update)?",
    r"(hi )?(could|can) you (share|tell me) the status of TKT",
    r"can you tell me when TKT is scheduled",
    r"please confirm the date",
    r"(ticket )?TKT when is the visit",
    r"my service TKT is it confirmed for tomorrow",
    r"TKT again",
    r"is it tomorrow or not",
    r"TKT kab hoga please batao",
]
FILLER = [
    r"hi|hello|thanks|thank you|regards",
    r"i need to take leave from work",
    r"booked on (monday|tuesday|wednesday|thursday|friday|saturday|sunday)",
]


def _matches(sentence, patterns):
    return any(re.fullmatch(p, sentence, re.IGNORECASE) for p in patterns)


def _sentences(text):
    text = TICKET.sub("TKT", text)
    parts = re.split(r"[.?!\n]+", text)
    cleaned = (" ".join(re.sub(r"[,:–—-]", " ", p).split()) for p in parts)
    return [s for s in cleaned if s]


def only_asks_about_visit(subject, body):
    subject = " ".join(TICKET.sub("TKT", re.sub(r"^(\s*re:)+", "", subject, flags=re.I)).split())
    sentences = _sentences(body)
    return (
        _matches(subject, SUBJECTS)
        and all(_matches(s, QUESTIONS + FILLER) for s in sentences)
        and any(_matches(s, QUESTIONS) for s in sentences)
    )


# --- 4. Drafts: fixed wording, facts copied from the ticket export -----------

def _day(iso):
    d = date.fromisoformat(iso)
    return f"{d:%A} {d.day} {d:%B %Y}"


def _slot(slot, joiner="and"):
    def hour(hhmm):
        h, m = map(int, hhmm.split(":"))
        minutes = f":{m:02d}" if m else ""
        return f"{(h - 1) % 12 + 1}{minutes} {'AM' if h < 12 else 'PM'}"
    start, end = slot.split("-")
    return f"{hour(start)} {joiner} {hour(end)}"


def _is_hinglish(body):
    return bool(re.search(r"\b(kab|batao|hoga|aayega)\b", body, re.IGNORECASE))


def status_draft(ticket, exported_at, body):
    when = datetime.fromisoformat(exported_at)
    as_of = f"{when.day} {when:%B}, {when:%H:%M}"
    day, slot, tid = _day(ticket["visit_date"]), _slot(ticket["slot"]), ticket["ticket"]
    if _is_hinglish(body):
        return (f"Namaste,\n\nAapki service visit ({tid}) {day} ko {_slot(ticket['slot'], 'se')} ke beech scheduled hai. "
                f"Yeh jaankari {as_of} tak ki hai.\n\nDhanyavaad,\nKelvin Customer Support")
    return (f"Hello,\n\nYour service visit for {tid} is scheduled for {day}, between {slot}. "
            f"This is from our schedule as of {as_of}.\n\nThank you,\nKelvin Customer Support")


CLARIFY_DRAFT = ("Hello,\n\nWe could not find a ticket from the number in your email. "
                 "Ticket numbers look like SR- followed by five digits. "
                 "Could you send us the full number?\n\nThank you,\nKelvin Customer Support")


# --- 5. Decide what happens to each email ------------------------------------

def triage_one(email, tickets, exported_at):
    subject, body = redact(email["subject"]), redact(email["body"])
    text = f"{subject}\n{body}"
    received = datetime.fromisoformat(email["received"]).date()
    full, partial = ticket_numbers(text)
    ticket = tickets.get(full[0]) if len(full) == 1 else None

    result = {"id": email["id"], "received": email["received"], "subject": subject,
              "body": body, "ticket_ids": full + partial, "ticket": ticket,
              "action": "person", "priority": NORMAL, "queue": "Service desk",
              "reason": "Not recognised as a plain visit question.", "draft": None}

    def decide(priority, queue, reason, action="person", draft=None):
        result.update(priority=priority, queue=queue, reason=reason, action=action, draft=draft)
        return result

    hits = [rule for rule in RULES if re.search(rule[0], text, re.IGNORECASE)]
    # Never drop mail that quotes a ticket: it is probably a customer.
    if full or partial:
        hits = [rule for rule in hits if rule[1] != NO_REPLY]
    if hits:
        hits.sort(key=lambda rule: RANK[rule[1]])
        _, priority, queue, reason = hits[0]
        return decide(priority, queue, reason)

    if partial and not full:
        if only_asks_about_visit(subject, body):
            return decide(NORMAL, "Ask for ticket number",
                          f"{partial[0]} is incomplete. Draft asks for it; we do not guess.",
                          "draft", CLARIFY_DRAFT)
        return decide(NORMAL, "Service desk", f"{partial[0]} is not a complete ticket number.")
    if len(full) > 1:
        return decide(NORMAL, "Service desk", "More than one ticket number.")
    if not full:
        return result
    if ticket is None:
        return decide(NORMAL, "Service desk",
                      f"{full[0]} is not in the export. It may be newer than the export or mistyped.")

    status, visit = ticket["status"], ticket["visit_date"]
    if status == "scheduled" and visit == received.isoformat():
        return decide(URGENT, "Visit due today",
                      "The export cannot show if the technician is on the way. Phone them.")
    if status == "unassigned":
        return decide(URGENT, "Unassigned ticket",
                      "Customer is asking, but no technician or date is assigned. Assign, then reply.")
    if status == "awaiting_part":
        return decide(NORMAL, "Parts", "Waiting for a part with no date. Get an ETA before replying.")
    if status != "scheduled":
        return decide(NORMAL, "Service desk", f"Ticket status is '{status}', not 'scheduled'.")
    if date.fromisoformat(visit) < received:
        return decide(URGENT, "Visit date passed", "Ticket still says scheduled. Check what happened.")
    if not only_asks_about_visit(subject, body):
        return decide(NORMAL, "Service desk",
                      "Says something beyond a visit question that we do not recognise. Read it.")
    return decide(NORMAL, "Visit status", "Plain visit question; ticket is scheduled.",
                  "draft", status_draft(ticket, exported_at, body))


def triage(data):
    export = data["open_tickets_export"]
    tickets = {t["ticket"]: t for t in export["tickets"]}
    emails = sorted(data["inbox"], key=lambda e: e["received"])
    results = [triage_one(e, tickets, export["exported_at"]) for e in emails]

    # Second pass, across the whole batch: look at all mail on the same ticket.
    for r in results:
        others = [o for o in results if o is not r and set(o["ticket_ids"]) & set(r["ticket_ids"])]
        r["related"] = [o["id"] for o in others]
        blockers = [o["id"] for o in others if o["action"] == "person"]
        if r["action"] == "draft" and blockers:
            r.update(action="person", draft=None,
                     reason=f"Another email on this ticket ({', '.join(blockers)}) needs a person first.")
    return results


# --- 6. Output ---------------------------------------------------------------

def ordered(results):
    return sorted(results, key=lambda r: (RANK[r["priority"]], r["action"] != "person", r["received"]))


def summary_markdown(results):
    counts = Counter("draft" if r["action"] == "draft" else r["priority"] for r in results)
    lines = [
        "# Inbox triage", "",
        f"{len(results)} emails: {counts[URGENT]} urgent, {counts['draft']} drafts to approve, "
        f"{counts[NORMAL]} other for a person, {counts[NO_REPLY]} needing no reply. Nothing is sent.",
        "", "| Email | Priority | Queue | Ticket | Draft? | Why / what to do |",
        "|---|---|---|---|---|---|",
    ]
    for r in ordered(results):
        why = r["reason"] + (f" (Same ticket: {', '.join(r['related'])}.)" if r["related"] else "")
        lines.append(f"| {r['id']} | {r['priority']} | {r['queue']} | {', '.join(r['ticket_ids']) or '-'} "
                     f"| {'yes' if r['draft'] else 'no'} | {why} |")
    lines += ["", "## Drafts awaiting approval", ""]
    for r in results:
        if r["draft"]:
            lines += [f"### {r['id']}", "", "```text", r["draft"], "```", ""]
    return "\n".join(lines) + "\n"


def write_outputs(data, outdir):
    results = triage(data)
    outdir.mkdir(parents=True, exist_ok=True)
    files = {
        "results.json": json.dumps(results, indent=2, ensure_ascii=False) + "\n",
        "summary.md": summary_markdown(results),
        "review.html": render_page(ordered(results)),
    }
    for name, content in files.items():
        (outdir / name).write_text(content, encoding="utf-8", newline="\n")
    return results


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("inbox", nargs="?", type=Path, default=HERE / "data" / "client-inbox.json")
    ap.add_argument("-o", "--out", type=Path, default=HERE / "out")
    args = ap.parse_args()
    results = write_outputs(json.loads(args.inbox.read_text(encoding="utf-8")), args.out)
    for r in ordered(results):
        mark = "DRAFT" if r["draft"] else r["priority"].upper()
        print(f"{r['id']}  {mark:<8}  {r['queue']}")
    print(f"\n{len(results)} emails. Nothing was sent. Open {args.out / 'review.html'} to review.")


if __name__ == "__main__":
    main()
