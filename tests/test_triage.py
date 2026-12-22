"""The part we least want wrong: an email getting a draft when it should not."""
import copy
import json
import re
import tempfile
import unittest
from pathlib import Path

import triage

DATA = json.loads((Path(__file__).parents[1] / "data" / "client-inbox.json").read_text(encoding="utf-8"))
TICKETS = {t["ticket"]: t for t in DATA["open_tickets_export"]["tickets"]}
EXPORTED = DATA["open_tickets_export"]["exported_at"]
DRAFTED = {"m05", "m09", "m12", "m14", "m17", "m19", "m22", "m24"}
URGENT = {"m01", "m03", "m04", "m07", "m11", "m13", "m15", "m20"}


def email(mail_id):
    return next(e for e in DATA["inbox"] if e["id"] == mail_id)


def run(body, subject="Status", received="2026-12-11T09:00:00+05:30"):
    mail = {"id": "x", "received": received, "subject": subject, "body": body}
    return triage.triage_one(mail, TICKETS, EXPORTED)


class SampleInbox(unittest.TestCase):
    def setUp(self):
        self.results = {r["id"]: r for r in triage.triage(DATA)}

    def test_all_24_come_out_with_the_expected_outcome(self):
        self.assertEqual(len(self.results), 24)
        self.assertEqual({i for i, r in self.results.items() if r["draft"]}, DRAFTED)
        self.assertEqual({i for i, r in self.results.items() if r["priority"] == "urgent"}, URGENT)

    def test_draft_facts_come_from_that_emails_own_ticket(self):
        expected = {"m05": ("12 December", "2 PM and 5 PM"), "m09": ("15 December", "10 AM and 1 PM"),
                    "m12": ("12 December", "10 AM and 1 PM"), "m17": ("12 December", "2 PM and 5 PM"),
                    "m19": ("13 December", "10 AM and 1 PM"), "m22": ("12 December", "10 AM and 1 PM"),
                    "m24": ("14 December", "2 PM se 5 PM")}
        for mail_id, facts in expected.items():
            for fact in facts:
                self.assertIn(fact, self.results[mail_id]["draft"], mail_id)


class DraftGateFailsSafe(unittest.TestCase):
    # Deliberately includes wording that none of the keyword rules know.
    ADDED = [
        "Also it is sparking", "The wire is melting", "My son got a zap from it",
        "there is water all over the floor", "please come on Sunday instead",
        "I no longer need the visit", "he asked for money", "pankha se dhuan aa raha hai",
        "बिजली का झटका लगा",
    ]

    def test_anything_extra_on_a_clean_email_stops_the_draft(self):
        for mail_id in DRAFTED:
            original = email(mail_id)
            for extra in self.ADDED:
                for joined in (f"{original['body']} {extra}.", f"{extra}, {original['body']}",
                               f"{original['body'].rstrip('?.')} and {extra}"):
                    with self.subTest(mail_id=mail_id, body=joined):
                        self.assertIsNone(run(joined, original["subject"])["draft"])

    def test_worrying_subject_stops_the_draft(self):
        self.assertIsNone(run("SR-40087 status please", subject="my house is flooded")["draft"])

    def test_no_guessing_about_tickets(self):
        for body in ("SR-99999 status please", "SR-400870 status please",
                     "SR-40087 status please. SR-40099 status please", "status please"):
            with self.subTest(body=body):
                draft = run(body)["draft"]
                self.assertTrue(draft is None or draft == triage.CLARIFY_DRAFT)
                self.assertNotIn("December", draft or "")

    def test_same_day_or_past_visit_is_never_drafted(self):
        for received in ("2026-12-12T08:00:00+05:30", "2026-12-13T08:00:00+05:30"):
            self.assertIsNone(run("SR-40087 status please", received=received)["draft"])

    def test_later_complaint_on_the_same_ticket_withdraws_the_draft(self):
        data = copy.deepcopy(DATA)
        data["inbox"].append({"id": "m99", "received": "2026-12-11T17:00:00+05:30",
                              "subject": "x", "body": "Please cancel SR-40087."})
        results = {r["id"]: r for r in triage.triage(data)}
        self.assertIsNone(results["m05"]["draft"])


class NoCustomerIsDropped(unittest.TestCase):
    def test_customer_wording_is_not_filed_as_needing_no_reply(self):
        for body in ("I can show you how it leaks", "Is there a partnership offer on service plans?",
                     "SR-40087: your platform used by so many brands still has not called me"):
            with self.subTest(body=body):
                self.assertNotEqual(run(body, subject="help")["priority"], triage.NO_REPLY)


class NothingSensitiveLeaks(unittest.TestCase):
    def test_id_and_phone_numbers_are_in_no_output_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            triage.write_outputs(DATA, Path(tmp))
            for f in Path(tmp).iterdir():
                digits = re.sub(r"[ .-]", "", f.read_text(encoding="utf-8"))
                self.assertNotIn("452188901234", digits, f.name)
                self.assertNotIn("9000011223", digits, f.name)

    def test_common_ways_of_typing_the_numbers(self):
        for raw in ("452188901234", "4521-8890-1234", "4521.8890.1234", "+919000011223",
                    "90000-11223", "4111 1111 1111 1111"):
            self.assertNotRegex(triage.redact(f"number {raw} ok"), r"\d{4}", raw)
        self.assertEqual(triage.redact("SR-40112 KH-77821"), "SR-40112 KH-77821")

    def test_email_text_cannot_inject_html_into_the_review_page(self):
        page = triage.render_page([run('<script>alert(1)</script> "><img src=x>')])
        self.assertNotIn("<script>alert", page)
        self.assertNotIn("<img", page)


if __name__ == "__main__":
    unittest.main()
