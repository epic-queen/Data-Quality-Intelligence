import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

from dqi.database import initialize
from dqi.service import create_dataset_from_text, create_manual_issue, submit_dataset, update_issue

HEADER = "CustomerID,CustomerName,Email,Phone,Country,OwnerEmail,CreatedDate"


class ServiceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.db = initialize(self.root / "test.db", reset=True)
        self.user = self.db.execute("SELECT * FROM users WHERE role='Contributor'").fetchone()

    def tearDown(self):
        self.db.close()
        self.temp.cleanup()

    def payload(self, text, name="Test"):
        return {"dataset_name": name, "source_system": "Test", "business_owner": "manager@example.com", "data_steward": "steward1@example.com", "file_name": "sample.csv", "csv_text": text}

    def valid_text(self):
        return HEADER + "\n" + "\n".join([
            "C001,Asha Rao,asha@example.com,9876543210,India,steward1@example.com,2026-01-01",
            "C002,Liam Smith,liam@example.com,2025550198,United States,manager@example.com,2026-02-01",
            "C003,Emma Brown,emma@example.com,02079460958,United Kingdom,steward1@example.com,2026-03-01",
        ])

    def process(self, text):
        dataset_id = create_dataset_from_text(self.db, self.user["id"], self.payload(text), self.root / "uploads")
        submit_dataset(self.db, dataset_id, 1000)
        return self.db.execute("SELECT * FROM datasets WHERE id=?", (dataset_id,)).fetchone()

    def test_valid_file_score_100(self):
        dataset = self.process(self.valid_text())
        self.assertEqual(dataset["status"], "Completed")
        self.assertEqual(dataset["total_rows"], 3)
        self.assertEqual(dataset["valid_rows"], 3)
        self.assertEqual(dataset["issue_count"], 0)
        self.assertEqual(dataset["quality_score"], 100.0)

    def test_bad_file_creates_nine_issues(self):
        tomorrow = (date.today() + timedelta(days=1)).isoformat()
        text = HEADER + "\n" + "\n".join([
            "C001,Asha Rao,asha@example.com,9876543210,India,steward1@example.com,2026-01-01",
            f"C002,,bad-email,12X,Atlantis,unknown@example.com,{tomorrow}",
            " c001 ,Duplicate,dup@example.com,9876543210,India,steward1@example.com,2026-01-01",
            "C004,No Owner,noowner@example.com,,India,,2026-01-01",
        ])
        dataset = self.process(text)
        self.assertEqual(dataset["issue_count"], 9)
        self.assertEqual(dataset["valid_rows"], 0)
        self.assertEqual(round(dataset["quality_score"], 2), 73.33)
        codes = [r[0] for r in self.db.execute("SELECT q.rule_code FROM issues i JOIN quality_rules q ON q.id=i.quality_rule_id")]
        self.assertEqual(codes.count("DQ-R005"), 2)

    def test_wrong_header_fails_without_rows(self):
        dataset = self.process(self.valid_text().replace("CustomerID", "CustomerId", 1))
        self.assertEqual(dataset["status"], "Failed")
        self.assertIn("header", dataset["error_summary"].lower())
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM data_rows").fetchone()[0], 0)

    def test_completed_dataset_cannot_reprocess(self):
        dataset = self.process(self.valid_text())
        with self.assertRaisesRegex(ValueError, "Only Draft"):
            submit_dataset(self.db, dataset["id"], 1000)

    def test_manual_issue_action_and_resolution(self):
        issue_id = create_manual_issue(self.db, self.user, {"title": "Manual defect", "description": "Needs review", "severity": "High", "assigned_to": "steward1@example.com"})
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM remediation_actions").fetchone()[0], 1)
        steward = self.db.execute("SELECT * FROM users WHERE role='Steward'").fetchone()
        with self.assertRaisesRegex(ValueError, "resolution comment"):
            update_issue(self.db, issue_id, steward, "resolve", "")
        update_issue(self.db, issue_id, steward, "resolve", "Corrected source")
        manager = self.db.execute("SELECT * FROM users WHERE role='Manager'").fetchone()
        update_issue(self.db, issue_id, manager, "verify")
        issue = self.db.execute("SELECT * FROM issues WHERE id=?", (issue_id,)).fetchone()
        self.assertEqual(issue["status"], "Closed")
        self.assertEqual(issue["verified_by"], "manager@example.com")

    def test_steward_cannot_verify(self):
        issue_id = create_manual_issue(self.db, self.user, {"title": "Manual defect", "description": "Needs review", "severity": "Medium"})
        steward = self.db.execute("SELECT * FROM users WHERE role='Steward'").fetchone()
        with self.assertRaises(PermissionError):
            update_issue(self.db, issue_id, steward, "verify")


if __name__ == "__main__":
    unittest.main()
