import importlib.util
from pathlib import Path
from datetime import date
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("classifier", ROOT / "src-sanitized/classify_local_sanitized.py")
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)

class ClassifierTests(unittest.TestCase):
    def test_demo_grouping_and_archive(self):
        rows = m.read_rows(ROOT / "demo/records.csv", ["Venue A", "Venue B", "Group", "Unassigned"])
        topics = m.make_topics(rows, date(2026, 12, 12))
        self.assertEqual((len(rows), len(topics)), (4, 3))
        self.assertTrue(any(len(t["steps"]) == 2 and t["state"] == "In progress" for t in topics))
        self.assertTrue(any(t["state"] == "Archived" and t["event_date"] == "2026-11-20" for t in topics))
        self.assertEqual(rows[-1]["category"], "inbox")

    def test_negated_completion_stays_open(self):
        for text in ["This is not completed yet", "It isn't done", "Is it completed?", "Completed but awaiting review"]:
            with self.subTest(text=text):
                rows = [dict(source="Sample", thread_id="t", text="Planning", date="2026-12-11"), dict(source="Sample", thread_id="t", text=text, date="2026-12-12")]
                self.assertEqual(m.make_topics(rows, date(2026,12,12))[0]["state"], "In progress")

    def test_positive_completion(self):
        self.assertTrue(m.completion_confirmed("The request is completed."))

    def test_unlabelled_input_rules(self):
        self.assertEqual(m.site_for("Venue A needs a supplier", "", ["Venue A", "Unassigned"]), "Venue A")
        self.assertEqual(m.category_for("Supplier compliance review", ""), "vendors")
        self.assertEqual(m.category_for("Please check this", ""), "inbox")

    def test_reference_date_controls_archive(self):
        rows = [dict(source="Sample", text="Dinner on 2026-12-20", date="2026-12-12")]
        self.assertEqual(m.make_topics(rows, date(2026,12,12))[0]["state"], "New")
        self.assertEqual(m.make_topics(rows, date(2026,12,21))[0]["state"], "Archived")

if __name__ == "__main__":
    unittest.main()
