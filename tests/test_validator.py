import unittest
from datetime import date

from dqi.validator import clean_phone, date_valid, email_valid, evaluate_rows, phone_valid, validate_contract

HEADER = "CustomerID,CustomerName,Email,Phone,Country,OwnerEmail,CreatedDate"


class ValidatorTests(unittest.TestCase):
    def test_contract_accepts_exact_header_and_trailing_blank(self):
        rows = validate_contract(HEADER + "\nC1,A,a@b.com,1234567,India,x@y.com,2026-01-01\n\n", 10)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["RowNumber"], 2)

    def test_wrong_header_rejected(self):
        with self.assertRaisesRegex(ValueError, "header"):
            validate_contract(HEADER.replace("CustomerID", "CustomerId") + "\n", 10)

    def test_eight_columns_rejected(self):
        with self.assertRaisesRegex(ValueError, "exactly 7"):
            validate_contract(HEADER + "\nC1,A,a@b.com,1234567,India,x@y.com,2026-01-01,extra", 10)

    def test_max_rows_enforced(self):
        text = HEADER + "\n" + "\n".join(f"C{i},A,a@b.com,1234567,India,x@y.com,2026-01-01" for i in range(3))
        with self.assertRaisesRegex(ValueError, "maximum is 2"):
            validate_contract(text, 2)

    def test_email(self):
        self.assertTrue(email_valid("a@b.com"))
        self.assertFalse(email_valid("bad-email"))
        self.assertFalse(email_valid("a@b"))

    def test_phone(self):
        self.assertTrue(phone_valid("+91 9876543210"))
        self.assertTrue(phone_valid("(020) 7946-0958"))
        self.assertFalse(phone_valid("12X"))
        self.assertFalse(phone_valid("123"))
        self.assertTrue(phone_valid(""))

    def test_clean_phone(self):
        self.assertEqual(clean_phone("+1 (202) 555-0198"), "12025550198")

    def test_date(self):
        today = date(2026, 11, 25)
        self.assertTrue(date_valid("2026-11-25", today))
        self.assertFalse(date_valid("2026-11-26", today))
        self.assertFalse(date_valid("25/11/2026", today))

    def test_duplicate_flags_original_and_later(self):
        rows = [
            {"RowNumber": 2, "CustomerID": " C1 ", "CustomerName": "A", "Email": "a@b.com", "Phone": "1234567", "Country": "India", "OwnerEmail": "x@y.com", "CreatedDate": "2026-01-01"},
            {"RowNumber": 3, "CustomerID": "c1", "CustomerName": "B", "Email": "b@b.com", "Phone": "", "Country": "India", "OwnerEmail": "x@y.com", "CreatedDate": "2026-01-01"},
        ]
        failures = evaluate_rows(rows, {"india"}, {"x@y.com"}, date(2026, 11, 25))
        self.assertIn("DQ-R005", failures[2])
        self.assertIn("DQ-R005", failures[3])

    def test_non_duplicate_rules(self):
        row = {"RowNumber": 2, "CustomerID": "", "CustomerName": "", "Email": "bad", "Phone": "12X", "Country": "Atlantis", "OwnerEmail": "unknown@example.com", "CreatedDate": "2099-01-01"}
        failures = set(evaluate_rows([row], {"india"}, {"owner@example.com"}, date(2026, 11, 25))[2])
        self.assertEqual(failures, {"DQ-R001", "DQ-R002", "DQ-R004", "DQ-R006", "DQ-R007", "DQ-R008", "DQ-R009"})


if __name__ == "__main__":
    unittest.main()
