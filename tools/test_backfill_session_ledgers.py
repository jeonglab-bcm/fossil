"""Run with python3 -m unittest discover -s tools -p test_backfill_session_ledgers.py."""

import json
import statistics
import unittest
from pathlib import Path

import backfill_session_ledgers as backfill
import session_page

ROOT = Path(__file__).resolve().parents[1]
PUBLISHED = dict(zip(
    ("PMC2430201 PMC2648748 PMC2661051 PMC2666661 PMC2711306 PMC2824146 "
     "PMC2853684 PMC3022898 PMC3196500 PMC3392844 PMC3499255 PMC4015815 "
     "PMC407845 PMC4079617 PMC522806").split(),
    (2, 3, 2, 1, 5, 3, 2, 2, 2, 4, 4, 4, 2, 2, 2),
))


class BackfillTests(unittest.TestCase):
    def test_retains_rows_and_accounting(self):
        texts = [
            " \n<task-notification>task finished</task-notification>",
            "<bash-input>pwd</bash-input>",
            "<bash-stdout>/home</bash-stdout>",
            "<command-name>/model</command-name>",
            "/compact",
            "[Request interrupted by user]",
            "<command-message>paper2repro</command-message><command-name>/paper2repro</command-name>",
            "Please continue (and explain /compact).",
        ]
        rows = [{"at": f"2026-01-01T00:00:0{i}+00:00", "text": text, "mid_turn": i in (0, 7)}
                for i, text in enumerate(texts)]
        ledger = {"human_prompts": 8, "mid_turn_prompts": 2, "system_notifications": 3,
                  "prompts": rows, "tokens_all": {"total": 123}, "tool_calls": 42}
        md = "| Human prompts | 8 (2 sent mid-turn) |\n\n## Conversation\n\n" + "".join(
            f"### User{' (sent mid-turn)' if row['mid_turn'] else ''} · "
            f"{row['at'][:19].replace('T', ' ')}\n\n{row['text']}\n\n"
            for row in rows
        )
        corrected, log = backfill.correct(ledger, md)
        self.assertEqual(corrected["prompts"], rows[6:])
        self.assertEqual(corrected["non_human_prompt_rows"], rows[:6])
        self.assertEqual(corrected["human_prompts"], 2)
        self.assertEqual(corrected["mid_turn_prompts"], 1)
        self.assertEqual(corrected["system_notifications"], 4)
        self.assertEqual(corrected["tokens_all"], ledger["tokens_all"])
        self.assertEqual(corrected["tool_calls"], ledger["tool_calls"])
        self.assertIn("| Human prompts | 2 (1 sent mid-turn) |", log)
        self.assertEqual(log.count("### System notification · "), 1)
        self.assertEqual(log.count("### Session event · "), 5)
        self.assertEqual(log.count("### User"), 2)
        self.assertEqual(backfill.correct(corrected, log), (corrected, log))
        with self.assertRaises(ValueError):
            backfill.correct(ledger, md.replace("00:00:00", "00:01:00"))

    def test_main_snapshot_and_published_pages(self):
        actual = {}
        for path in sorted(ROOT.glob("PMC*/session/ledger.json")):
            ledger = json.loads(path.read_text())
            paper = path.parents[1]
            md = path.with_name("conversation.md").read_text()
            with self.subTest(paper=paper.name):
                self.assertEqual(backfill.correct(ledger, md), (ledger, md))
                self.assertEqual(len(ledger["prompts"]), ledger["human_prompts"])
                self.assertEqual(sum(row["mid_turn"] for row in ledger["prompts"]),
                                 ledger["mid_turn_prompts"])
                if paper.name in PUBLISHED:
                    actual[paper.name] = ledger["human_prompts"]
                    site = ROOT / "site" / paper.name
                    self.assertIn(session_page.block(paper), (site / "index.html").read_text())
                    self.assertEqual((site / "session.html").read_text(), session_page.session_page(paper))
        self.assertEqual(actual, PUBLISHED)
        self.assertEqual(sum(actual.values()), 40)
        self.assertEqual(statistics.median(actual.values()), 2)
        self.assertEqual((min(actual.values()), max(actual.values())), (1, 5))


if __name__ == "__main__":
    unittest.main()
