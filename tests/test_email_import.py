import csv
import os
import tempfile
import unittest

from helpers import ROOT, write_temp
from deadtime.csvio import read_events
from deadtime.email_import import (
    EmailImportError, email_to_events, load_roles, normalize_subject, read_messages, role_for,
)
from deadtime.metrics import analyze

ROLES = "pattern,role\n@clients.example.test,customer\ndesk@team.example.test,sales\nboss@team.example.test,manager\n"

EML_1 = """From: Client One <asker@clients.example.test>
To: desk@team.example.test
Date: Mon, 02 Mar 2026 09:00:00 +0000
Subject: JOB-77 please quote
Message-ID: <a1@clients.example.test>

Please quote.
"""
EML_2 = """From: Desk <desk@team.example.test>
To: asker@clients.example.test
Date: Mon, 02 Mar 2026 11:00:00 +0000
Subject: Re: JOB-77 please quote
Message-ID: <a2@team.example.test>
In-Reply-To: <a1@clients.example.test>

On it.
"""
EML_3 = """From: Boss <boss@team.example.test>
To: desk@team.example.test
Date: Mon, 02 Mar 2026 16:00:00 +0000
Subject: Re: JOB-77 please quote
Message-ID: <a3@team.example.test>

Approved.
"""
OTHER = """From: Stranger <someone@elsewhere.example.test>
To: desk@team.example.test
Date: Tue, 03 Mar 2026 10:00:00 +0000
Subject: Different thing

Hello.
"""


def folder_with(*messages):
    folder = tempfile.mkdtemp(prefix="deadtime-eml-")
    for i, text in enumerate(messages):
        with open(os.path.join(folder, "m%d.eml" % i), "w", encoding="utf-8") as handle:
            handle.write(text)
    return folder


def run(inputs, **kw):
    folder = tempfile.mkdtemp(prefix="deadtime-out-")
    roles = write_temp(ROLES, "roles.csv", folder)
    out = os.path.join(folder, "events.csv")
    stats = email_to_events(inputs, roles, out, **kw)
    with open(out, newline="", encoding="utf-8") as handle:
        return stats, list(csv.DictReader(handle)), out


class EmailImportTest(unittest.TestCase):
    def test_eml_folder_becomes_one_job_with_roles(self):
        stats, rows, _ = run([folder_with(EML_1, EML_2, EML_3)], job_pattern=r"JOB-[0-9]+")
        self.assertEqual((stats["messages"], stats["jobs"]), (3, 1))
        self.assertEqual([r["role"] for r in rows], ["customer", "sales", "manager"])
        self.assertEqual({r["job_id"] for r in rows}, {"JOB-77"})

    def test_output_holds_no_address_and_no_name(self):
        _, _, out = run([folder_with(EML_1, EML_2, EML_3)], job_pattern=r"JOB-[0-9]+")
        with open(out, encoding="utf-8") as handle:
            text = handle.read()
        for needle in ("@", "Client One", "Desk", "Boss", "asker"):
            self.assertNotIn(needle, text)

    def test_unmapped_sender_becomes_unknown_and_is_counted(self):
        stats, rows, _ = run([folder_with(EML_1, OTHER)])
        self.assertEqual(stats["unmapped_senders"], 1)
        self.assertIn("unknown", [r["role"] for r in rows])

    def test_customer_messages_are_zero_length_arrivals(self):
        _, rows, _ = run([folder_with(EML_1, EML_2)], job_pattern=r"JOB-[0-9]+")
        first = rows[0]
        self.assertEqual(first["started"], first["finished"])
        self.assertEqual(first["step"], "arrival")

    def test_internal_reply_gets_assumed_working_time_and_says_so(self):
        _, rows, _ = run([folder_with(EML_1, EML_2)], job_pattern=r"JOB-[0-9]+", assumed_minutes=10)
        reply = rows[1]
        self.assertEqual(reply["started"], "2026-03-02T10:50:00Z")
        self.assertEqual(reply["finished"], "2026-03-02T11:00:00Z")
        self.assertIn("ASSUMED", reply["note"])

    def test_assumed_time_never_starts_before_the_previous_message(self):
        _, rows, _ = run([folder_with(EML_2, EML_3)], job_pattern=r"JOB-[0-9]+", assumed_minutes=240)
        self.assertEqual(rows[1]["started"], "2026-03-02T12:00:00Z")  # 16:00 minus 4h would be 12:00, after 11:00

    def test_zero_assumed_minutes_counts_no_working_time(self):
        _, rows, out = run([folder_with(EML_1, EML_2, EML_3)], job_pattern=r"JOB-[0-9]+", assumed_minutes=0)
        job = analyze(read_events(out))[0]
        self.assertEqual(job.working_s, 0)
        self.assertEqual(job.lead_s, 7 * 3600)

    def test_bad_assumed_minutes_is_refused(self):
        with self.assertRaises(EmailImportError):
            run([folder_with(EML_1)], assumed_minutes=-1)

    def test_replies_are_grouped_by_references_when_the_subject_has_no_id(self):
        plain = EML_2.replace("JOB-77 ", "").replace("Re: please quote", "Re: please quote")
        first = EML_1.replace("JOB-77 ", "")
        stats, _, _ = run([folder_with(first, plain)])
        self.assertEqual(stats["jobs"], 1)

    def test_subject_normalisation(self):
        self.assertEqual(normalize_subject("RE: Fwd:  Quote   Needed "), "quote needed")

    def test_mbox_and_plain_text_exports_are_read(self):
        folder = tempfile.mkdtemp(prefix="deadtime-mbox-")
        mbox = os.path.join(folder, "mail.mbox")
        with open(mbox, "w", encoding="utf-8") as handle:
            handle.write("From asker@clients.example.test Mon Mar  2 09:00:00 2026\n" + EML_1 + "\n")
            handle.write("From desk@team.example.test Mon Mar  2 11:00:00 2026\n" + EML_2 + "\n")
        messages, skipped = read_messages([mbox])
        self.assertEqual((len(messages), skipped), (2, 0))
        text = write_temp(EML_1 + "===\n" + EML_2, "thread.txt", folder)
        messages, skipped = read_messages([text])
        self.assertEqual((len(messages), skipped), (2, 0))

    def test_a_block_without_a_date_is_skipped_and_counted(self):
        text = write_temp("From: a@clients.example.test\nSubject: x\n\nno date\n===\n" + EML_1, "thread.txt")
        messages, skipped = read_messages([text])
        self.assertEqual((len(messages), skipped), (1, 1))

    def test_dates_in_other_zones_become_the_same_utc_instants(self):
        shifted = EML_1.replace("+0000", "-0500")
        messages, _ = read_messages([write_temp(shifted, "a.eml")])
        self.assertEqual(messages[0].when.hour, 14)

    def test_the_roles_file_must_have_rows(self):
        with self.assertRaises(EmailImportError):
            load_roles(write_temp("pattern,role\n", "roles.csv"))

    def test_role_matching_uses_address_or_name(self):
        roles = load_roles(write_temp(ROLES, "roles.csv"))
        self.assertEqual(role_for("", "x@clients.example.test", roles), "customer")
        self.assertEqual(role_for("", "nobody@else.example.test", roles), None)

    def test_the_shipped_sample_export_works_end_to_end(self):
        folder = tempfile.mkdtemp(prefix="deadtime-sample-")
        out = os.path.join(folder, "events.csv")
        stats = email_to_events([os.path.join(ROOT, "data", "sample-email-export.txt")],
                                os.path.join(ROOT, "data", "sample-email-roles.csv"), out, job_pattern=r"INQ-[0-9]+")
        self.assertEqual((stats["messages"], stats["jobs"], stats["unmapped_senders"]), (8, 2, 0))
        jobs = {j.job_id: j for j in analyze(read_events(out))}
        self.assertEqual(sorted(jobs), ["INQ-9001", "INQ-9002"])
        self.assertTrue(jobs["INQ-9001"].lead_s > 8 * 86400)


if __name__ == "__main__":
    unittest.main()
