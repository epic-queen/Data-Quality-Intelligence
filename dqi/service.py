import traceback
import uuid
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from .validator import applicable_count, evaluate_rows, normalize, validate_contract

SEVERITY_DAYS = {"Critical": 1, "High": 3, "Medium": 7, "Low": 14}
FIELD_MAP = {
    "CustomerID": "CustomerID",
    "CustomerName": "CustomerName",
    "Email": "Email",
    "Phone": "Phone",
    "Country": "Country",
    "OwnerEmail": "OwnerEmail",
    "CreatedDate": "CreatedDate",
}


def now_iso():
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def create_dataset(db, user_id, form, file_storage, upload_folder):
    cursor = db.execute(
        """INSERT INTO datasets
        (dataset_name,dataset_type,data_domain,source_system,business_owner,data_steward,version_label,created_by)
        VALUES(?,?,?,?,?,?,?,?)""",
        (
            form.get("dataset_name", "").strip(),
            "Customer Master",
            "Customer",
            form.get("source_system", "").strip(),
            form.get("business_owner", "").strip(),
            form.get("data_steward", "").strip(),
            form.get("version_label", "").strip(),
            user_id,
        ),
    )
    dataset_id = cursor.lastrowid
    db.execute(
        "UPDATE datasets SET dataset_number=? WHERE id=?",
        (f"DQI-DS-{dataset_id:05d}", dataset_id),
    )
    if file_storage and file_storage.filename:
        if not file_storage.filename.lower().endswith(".csv"):
            raise ValueError("Only .csv files are accepted.")
        safe_name = f"dataset-{dataset_id}-{uuid.uuid4().hex[:8]}.csv"
        target = Path(upload_folder) / safe_name
        file_storage.save(target)
        db.execute(
            "UPDATE datasets SET file_name=?,file_path=? WHERE id=?",
            (file_storage.filename, str(target), dataset_id),
        )
    db.commit()
    return dataset_id


def create_dataset_from_text(db, user_id, payload, upload_folder):
    """Create a Draft dataset from browser/CLI JSON and persist its CSV evidence."""
    name = (payload.get("dataset_name") or "").strip()
    business_owner = (payload.get("business_owner") or "").strip()
    if not name or not business_owner:
        raise ValueError("Dataset name and business owner are required.")
    cursor = db.execute(
        """INSERT INTO datasets
        (dataset_name,dataset_type,data_domain,source_system,business_owner,data_steward,version_label,created_by)
        VALUES(?,?,?,?,?,?,?,?)""",
        (
            name,
            "Customer Master",
            "Customer",
            (payload.get("source_system") or "").strip(),
            business_owner,
            (payload.get("data_steward") or "").strip(),
            (payload.get("version_label") or "").strip(),
            user_id,
        ),
    )
    dataset_id = cursor.lastrowid
    db.execute("UPDATE datasets SET dataset_number=? WHERE id=?", (f"DQI-DS-{dataset_id:05d}", dataset_id))
    csv_text = payload.get("csv_text")
    file_name = (payload.get("file_name") or "").strip()
    if csv_text is not None:
        if not file_name.lower().endswith(".csv"):
            raise ValueError("Only .csv files are accepted.")
        target_dir = Path(upload_folder)
        target_dir.mkdir(parents=True, exist_ok=True)
        target = target_dir / f"dataset-{dataset_id}-{uuid.uuid4().hex[:8]}.csv"
        target.write_text(str(csv_text), encoding="utf-8")
        db.execute("UPDATE datasets SET file_name=?,file_path=? WHERE id=?", (file_name, str(target), dataset_id))
    db.commit()
    return dataset_id


def submit_dataset(db, dataset_id, max_rows):
    dataset = db.execute("SELECT * FROM datasets WHERE id=?", (dataset_id,)).fetchone()
    if dataset is None:
        raise ValueError("Dataset not found.")
    if dataset["status"] != "Draft":
        raise ValueError("Only Draft datasets can be submitted.")
    if not dataset["file_path"]:
        raise ValueError("Upload a CSV file before submitting.")
    db.execute(
        "UPDATE datasets SET status='Submitted',submitted_on=?,error_summary=NULL WHERE id=?",
        (now_iso(), dataset_id),
    )
    db.commit()
    process_dataset(db, dataset_id, max_rows)


def process_dataset(db, dataset_id, max_rows):
    dataset = db.execute("SELECT * FROM datasets WHERE id=?", (dataset_id,)).fetchone()
    correlation_id = str(uuid.uuid4())
    started = now_iso()
    db.execute(
        "UPDATE datasets SET status='Processing',processing_started=?,correlation_id=? WHERE id=?",
        (started, correlation_id, dataset_id),
    )
    run = db.execute(
        """INSERT INTO processing_runs(dataset_id,correlation_id,status,stage,started_on)
        VALUES(?,?,'Started','Initialize',?)""",
        (dataset_id, correlation_id, started),
    )
    run_id = run.lastrowid
    db.execute("UPDATE processing_runs SET run_number=? WHERE id=?", (f"DQI-RUN-{run_id:06d}", run_id))
    db.commit()

    try:
        db.execute("UPDATE processing_runs SET stage='Validate contract' WHERE id=?", (run_id,))
        db.commit()
        raw = Path(dataset["file_path"]).read_bytes()
        try:
            text = raw.decode("utf-8-sig")
        except UnicodeDecodeError as exc:
            raise ValueError("The file must use UTF-8 encoding.") from exc
        rows = validate_contract(text, max_rows)

        countries = {
            r["normalized_value"]
            for r in db.execute("SELECT normalized_value FROM reference_values WHERE list_name='Country' AND active=1")
        }
        owners = {
            normalize(r["owner_email"])
            for r in db.execute("SELECT owner_email FROM data_owners WHERE active=1")
        }
        rules = {
            r["rule_code"]: r
            for r in db.execute("SELECT * FROM quality_rules WHERE enabled=1 ORDER BY evaluation_order")
        }

        db.execute("UPDATE processing_runs SET stage='Create rows',rows_read=? WHERE id=?", (len(rows), run_id))
        row_db_ids = {}
        for row in rows:
            cursor = db.execute(
                """INSERT INTO data_rows
                (dataset_id,row_number,customer_id,customer_name,email,phone,country,owner_email,
                 created_date_text,normalized_customer_id,raw_line)
                VALUES(?,?,?,?,?,?,?,?,?,?,?)""",
                (
                    dataset_id,
                    row["RowNumber"],
                    row["CustomerID"],
                    row["CustomerName"],
                    row["Email"],
                    row["Phone"],
                    row["Country"],
                    row["OwnerEmail"],
                    row["CreatedDate"],
                    normalize(row["CustomerID"]),
                    None,
                ),
            )
            row_db_ids[row["RowNumber"]] = cursor.lastrowid

        db.execute("UPDATE processing_runs SET stage='Evaluate rules',rows_created=? WHERE id=?", (len(rows), run_id))
        failures = evaluate_rows(rows, countries, owners)

        by_key = defaultdict(list)
        for row in rows:
            key = normalize(row["CustomerID"])
            if key:
                by_key[key].append(row)
        for key, grouped in by_key.items():
            first_id = row_db_ids[grouped[0]["RowNumber"]]
            db.execute(
                "INSERT INTO duplicate_keys(composite_key,dataset_id,normalized_key,first_data_row_id,duplicate_flag) VALUES(?,?,?,?,?)",
                (f"{dataset_id}|{key}", dataset_id, key, first_id, 1 if len(grouped) > 1 else 0),
            )

        issue_count = 0
        critical_count = 0
        failed_by_rule = Counter()
        source_by_row = {r["RowNumber"]: r for r in rows}
        for row_number, codes in failures.items():
            source = source_by_row[row_number]
            data_row_id = row_db_ids[row_number]
            row_issue_count = 0
            for code in codes:
                rule = rules.get(code)
                if rule is None:
                    continue
                value = source.get(FIELD_MAP[rule["target_field"]], "")
                due = (date.today() + timedelta(days=SEVERITY_DAYS[rule["severity"]])).isoformat()
                unique_key = f"{dataset_id}|{data_row_id}|{code}"
                cursor = db.execute(
                    """INSERT OR IGNORE INTO issues
                    (title,issue_source,dataset_id,data_row_id,quality_rule_id,unique_issue_key,
                     field_name,current_value,description,severity,status,due_date)
                    VALUES(?, 'Automatic', ?, ?, ?, ?, ?, ?, ?, ?, 'New', ?)""",
                    (
                        rule["error_message"], dataset_id, data_row_id, rule["id"], unique_key,
                        rule["target_field"], value[:500], rule["error_message"], rule["severity"], due,
                    ),
                )
                if cursor.rowcount:
                    issue_id = cursor.lastrowid
                    db.execute("UPDATE issues SET issue_number=? WHERE id=?", (f"DQI-IS-{issue_id:06d}", issue_id))
                    issue_count += 1
                    row_issue_count += 1
                    failed_by_rule[code] += 1
                    critical_count += int(rule["severity"] == "Critical")
            db.execute(
                "UPDATE data_rows SET issue_count=?,is_valid=? WHERE id=?",
                (row_issue_count, 1 if row_issue_count == 0 else 0, data_row_id),
            )

        for row in rows:
            if row["RowNumber"] not in failures:
                db.execute("UPDATE data_rows SET issue_count=0,is_valid=1 WHERE id=?", (row_db_ids[row["RowNumber"]],))

        deduction = 0.0
        for code, rule in rules.items():
            denominator = applicable_count(code, rows)
            if denominator:
                deduction += float(rule["weight"]) * failed_by_rule[code] / denominator
        score = round(max(0.0, 100.0 - deduction), 2)
        valid_rows = db.execute(
            "SELECT COUNT(*) FROM data_rows WHERE dataset_id=? AND is_valid=1", (dataset_id,)
        ).fetchone()[0]
        ended = now_iso()
        db.execute(
            """UPDATE datasets SET status='Completed',processing_completed=?,total_rows=?,valid_rows=?,
            issue_count=?,critical_issue_count=?,quality_score=?,error_summary=NULL WHERE id=?""",
            (ended, len(rows), valid_rows, issue_count, critical_count, score, dataset_id),
        )
        db.execute(
            """UPDATE processing_runs SET status='Succeeded',stage='Completed',ended_on=?,
            rows_created=?,issues_created=? WHERE id=?""",
            (ended, len(rows), issue_count, run_id),
        )
        db.commit()
    except Exception as exc:
        db.rollback()
        safe = str(exc) if isinstance(exc, ValueError) else "Processing failed unexpectedly. Use the correlation ID for support."
        technical = traceback.format_exc(limit=8)
        ended = now_iso()
        db.execute(
            "UPDATE datasets SET status='Failed',processing_completed=?,error_summary=?,correlation_id=? WHERE id=?",
            (ended, safe, correlation_id, dataset_id),
        )
        db.execute(
            """UPDATE processing_runs SET status='Failed',stage=COALESCE(stage,'Unknown'),ended_on=?,
            safe_error=?,technical_error=? WHERE id=?""",
            (ended, safe, technical, run_id),
        )
        db.commit()


def create_manual_issue(db, user, form):
    severity = form.get("severity", "Medium")
    due = (date.today() + timedelta(days=SEVERITY_DAYS[severity])).isoformat()
    cursor = db.execute(
        """INSERT INTO issues(title,issue_source,description,severity,status,assigned_to,due_date,created_by)
        VALUES(?,'Manual',?,?,'New',?,?,?)""",
        (
            form.get("title", "").strip(),
            form.get("description", "").strip(),
            severity,
            form.get("assigned_to", "").strip() or None,
            due,
            user["id"],
        ),
    )
    issue_id = cursor.lastrowid
    db.execute("UPDATE issues SET issue_number=? WHERE id=?", (f"DQI-IS-{issue_id:06d}", issue_id))
    db.execute(
        "INSERT INTO remediation_actions(issue_id,action_type,to_status,comment,performed_by) VALUES(?,?,?,?,?)",
        (issue_id, "Created", "New", "Manual issue registered", user["email"]),
    )
    db.commit()
    return issue_id


def update_issue(db, issue_id, user, action, comment="", assigned_to=""):
    issue = db.execute("SELECT * FROM issues WHERE id=?", (issue_id,)).fetchone()
    if issue is None:
        raise ValueError("Issue not found.")
    old = issue["status"]
    role = user["role"]
    updates = {}
    action_type = action.title()

    if action == "assign":
        if role not in ("Steward", "Manager", "Administrator"):
            raise PermissionError("You do not have permission to assign issues.")
        if not assigned_to.strip():
            raise ValueError("Choose or enter an assignee.")
        updates = {"assigned_to": assigned_to.strip(), "status": "Assigned"}
    elif action == "start":
        if role not in ("Steward", "Manager", "Administrator"):
            raise PermissionError("You do not have permission to start work.")
        updates = {"status": "In Progress"}
    elif action == "resolve":
        if role not in ("Steward", "Manager", "Administrator"):
            raise PermissionError("You do not have permission to resolve issues.")
        if not comment.strip():
            raise ValueError("Enter a resolution comment before resolving.")
        updates = {"status": "Resolved", "resolution_comment": comment.strip(), "resolved_on": now_iso(), "resolved_by": user["email"]}
    elif action == "verify":
        if role not in ("Manager", "Administrator"):
            raise PermissionError("Only a manager or administrator can close an issue.")
        if old != "Resolved":
            raise ValueError("Only a Resolved issue can be verified and closed.")
        updates = {"status": "Closed", "verified_on": now_iso(), "verified_by": user["email"], "closed_on": now_iso()}
    elif action == "reject":
        if role not in ("Manager", "Administrator"):
            raise PermissionError("Only a manager or administrator can reject a resolution.")
        if not comment.strip():
            raise ValueError("Enter a rejection reason.")
        updates = {"status": "In Progress"}
    else:
        raise ValueError("Unknown issue action.")

    assignments = ",".join(f"{column}=?" for column in updates)
    db.execute(f"UPDATE issues SET {assignments} WHERE id=?", (*updates.values(), issue_id))
    new_status = updates.get("status", old)
    db.execute(
        """INSERT INTO remediation_actions(issue_id,action_type,from_status,to_status,comment,performed_by)
        VALUES(?,?,?,?,?,?)""",
        (issue_id, action_type, old, new_status, comment.strip() or None, user["email"]),
    )
    db.commit()


def mark_overdue(db):
    today = date.today().isoformat()
    cursor = db.execute(
        """UPDATE issues SET sla_breached=1
        WHERE due_date < ? AND status NOT IN ('Resolved','Closed') AND sla_breached=0""",
        (today,),
    )
    db.commit()
    return cursor.rowcount
