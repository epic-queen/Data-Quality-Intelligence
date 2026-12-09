from datetime import date

RULES = [
    ("DQ-R001", "Customer ID required", "Completeness", "CustomerID", "Required", "Critical", 15, "Customer ID is required", 1),
    ("DQ-R002", "Customer name required", "Completeness", "CustomerName", "Required", "High", 10, "Customer name is required", 2),
    ("DQ-R003", "Email required", "Completeness", "Email", "Required", "High", 10, "Email is required", 3),
    ("DQ-R004", "Email basic format", "Validity", "Email", "EmailFormat", "High", 15, "Email must use a basic local@domain.tld format", 4),
    ("DQ-R005", "Customer ID unique", "Uniqueness", "CustomerID", "Duplicate", "Critical", 20, "Customer ID is duplicated within this dataset", 5),
    ("DQ-R006", "Country allowed", "Validity", "Country", "AllowedValue", "Medium", 10, "Country is not in the active reference list", 6),
    ("DQ-R007", "Owner active", "Ownership", "OwnerEmail", "OwnerExists", "High", 10, "Owner email is blank, unknown, or inactive", 7),
    ("DQ-R008", "Created date valid", "Timeliness", "CreatedDate", "Date", "Medium", 5, "Created date must be yyyy-MM-dd and not in the future", 8),
    ("DQ-R009", "Phone basic format", "Validity", "Phone", "PhoneFormat", "Low", 5, "Phone must contain 7-15 digits after common separators are removed", 9),
]

USERS = [
    ("Casey Contributor", "contributor@example.com", "Contributor"),
    ("Sam Steward", "steward1@example.com", "Steward"),
    ("Morgan Manager", "manager@example.com", "Manager"),
    ("Alex Administrator", "admin@example.com", "Administrator"),
]

COUNTRIES = ["India", "United States", "United Kingdom", "Germany", "Australia"]
OWNERS = [
    ("steward1@example.com", "Sam Steward", "Customer"),
    ("manager@example.com", "Morgan Manager", "Customer"),
]


def seed_all(db):
    db.executemany(
        "INSERT OR IGNORE INTO users(display_name,email,role) VALUES(?,?,?)", USERS
    )
    db.executemany(
        """INSERT OR IGNORE INTO quality_rules
        (rule_code,name,dimension,target_field,rule_type,severity,weight,error_message,evaluation_order,enabled)
        VALUES(?,?,?,?,?,?,?,?,?,1)""",
        RULES,
    )
    db.executemany(
        "INSERT OR IGNORE INTO reference_values(list_name,code,display_value,normalized_value,active,sort_order) VALUES('Country',?,?,?,?,?)",
        [(c[:3].upper(), c, c.lower(), 1, i) for i, c in enumerate(COUNTRIES, start=1)],
    )
    db.executemany(
        "INSERT OR IGNORE INTO data_owners(owner_email,display_name,data_domain,active,effective_from) VALUES(?,?,?,?,?)",
        [(email, name, domain, 1, date.today().isoformat()) for email, name, domain in OWNERS],
    )
    db.commit()
