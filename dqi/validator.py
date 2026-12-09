import re
from collections import defaultdict
from datetime import date, datetime

EXPECTED_HEADERS = [
    "CustomerID",
    "CustomerName",
    "Email",
    "Phone",
    "Country",
    "OwnerEmail",
    "CreatedDate",
]

EMAIL_RE = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")


def normalize(value):
    return (value or "").strip().lower()


def clean_phone(value):
    cleaned = value or ""
    for char in "+- ()":
        cleaned = cleaned.replace(char, "")
    return cleaned


def email_valid(value):
    return bool(EMAIL_RE.fullmatch((value or "").strip()))


def phone_valid(value):
    if not (value or "").strip():
        return True
    cleaned = clean_phone(value.strip())
    return cleaned.isdigit() and 7 <= len(cleaned) <= 15


def date_valid(value, today=None):
    today = today or date.today()
    try:
        parsed = datetime.strptime((value or "").strip(), "%Y-%m-%d").date()
    except ValueError:
        return False
    return parsed <= today


def validate_contract(csv_text, max_rows):
    text = csv_text.replace("\r\n", "\n").replace("\r", "\n")
    lines = text.split("\n")
    while lines and not lines[-1].strip():
        lines.pop()
    if not lines:
        raise ValueError("The CSV file is empty.")
    if lines[0] != ",".join(EXPECTED_HEADERS):
        raise ValueError(
            "The CSV header must exactly match: " + ",".join(EXPECTED_HEADERS)
        )
    data_lines = lines[1:]
    if len(data_lines) > max_rows:
        raise ValueError(f"The file contains {len(data_lines)} rows; the maximum is {max_rows}.")
    parsed = []
    for line_number, line in enumerate(data_lines, start=2):
        if not line.strip():
            continue
        columns = line.split(",")
        if len(columns) != 7:
            raise ValueError(
                f"Line {line_number} has {len(columns)} columns; exactly 7 are required. "
                "Quoted commas and multiline fields are not supported in this MVP."
            )
        parsed.append({name: columns[i].strip() for i, name in enumerate(EXPECTED_HEADERS)} | {"RowNumber": line_number})
    return parsed


def evaluate_rows(rows, countries, owners, today=None):
    """Return {row_number: [rule_codes]} using the nine approved MVP rules."""
    today = today or date.today()
    failures = defaultdict(list)
    normalized_ids = defaultdict(list)

    for row in rows:
        n = row["RowNumber"]
        customer_id = row["CustomerID"].strip()
        email = row["Email"].strip()
        phone = row["Phone"].strip()
        if not customer_id:
            failures[n].append("DQ-R001")
        else:
            normalized_ids[normalize(customer_id)].append(n)
        if not row["CustomerName"].strip():
            failures[n].append("DQ-R002")
        if not email:
            failures[n].append("DQ-R003")
        elif not email_valid(email):
            failures[n].append("DQ-R004")
        if normalize(row["Country"]) not in countries:
            failures[n].append("DQ-R006")
        if normalize(row["OwnerEmail"]) not in owners:
            failures[n].append("DQ-R007")
        if not date_valid(row["CreatedDate"], today):
            failures[n].append("DQ-R008")
        if phone and not phone_valid(phone):
            failures[n].append("DQ-R009")

    for row_numbers in normalized_ids.values():
        if len(row_numbers) > 1:
            for n in row_numbers:
                failures[n].append("DQ-R005")
    return failures


def applicable_count(rule_code, rows):
    if rule_code == "DQ-R004":
        return sum(bool(r["Email"].strip()) for r in rows)
    if rule_code == "DQ-R005":
        return sum(bool(r["CustomerID"].strip()) for r in rows)
    if rule_code == "DQ-R009":
        return sum(bool(r["Phone"].strip()) for r in rows)
    return len(rows)
