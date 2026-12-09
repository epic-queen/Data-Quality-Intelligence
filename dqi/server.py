import json
import mimetypes
import re
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from .database import connect
from .service import (
    create_dataset_from_text,
    create_manual_issue,
    mark_overdue,
    submit_dataset,
    update_issue,
)

ROLE_LEVEL = {"Contributor": 1, "Steward": 2, "Manager": 3, "Administrator": 4}


def rows_to_dicts(rows):
    return [dict(row) for row in rows]


def create_handler(database_path, upload_folder, max_rows, web_root=None):
    web_root = Path(web_root or Path(__file__).resolve().parents[1] / "web")

    class DQIHandler(BaseHTTPRequestHandler):
        server_version = "DQIPlatform/1.0"

        def log_message(self, fmt, *args):
            print(f"[{self.log_date_time_string()}] {fmt % args}")

        def send_json(self, payload, status=200):
            body = json.dumps(payload, default=str).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def send_error_json(self, status, message):
            self.send_json({"error": message}, status)

        def read_json(self):
            try:
                length = int(self.headers.get("Content-Length", "0"))
                if length > 10 * 1024 * 1024:
                    raise ValueError("Request is too large.")
                raw = self.rfile.read(length)
                return json.loads(raw.decode("utf-8")) if raw else {}
            except (ValueError, json.JSONDecodeError, UnicodeDecodeError) as exc:
                raise ValueError("Request body must be valid UTF-8 JSON.") from exc

        def db(self):
            return connect(database_path)

        def current_user(self, db, required=True):
            raw = self.headers.get("X-User-ID", "")
            user = None
            if raw.isdigit():
                user = db.execute("SELECT * FROM users WHERE id=?", (int(raw),)).fetchone()
            if required and user is None:
                self.send_error_json(HTTPStatus.UNAUTHORIZED, "Choose a demo persona first.")
            return user

        def require_role(self, db, minimum):
            user = self.current_user(db)
            if user is None:
                return None
            if ROLE_LEVEL.get(user["role"], 0) < ROLE_LEVEL[minimum]:
                self.send_error_json(HTTPStatus.FORBIDDEN, f"This action requires the {minimum} role or higher.")
                return None
            return user

        def serve_static(self, request_path):
            relative = "index.html" if request_path in ("/", "/index.html") else request_path.lstrip("/")
            target = (web_root / relative).resolve()
            if web_root.resolve() not in target.parents and target != web_root.resolve():
                self.send_error(404)
                return
            if not target.is_file():
                target = web_root / "index.html"
            content = target.read_bytes()
            mime = mimetypes.guess_type(target.name)[0] or "application/octet-stream"
            self.send_response(200)
            self.send_header("Content-Type", mime + ("; charset=utf-8" if mime.startswith("text/") or mime == "application/javascript" else ""))
            self.send_header("Content-Length", str(len(content)))
            self.end_headers()
            self.wfile.write(content)

        def do_GET(self):
            parsed = urlparse(self.path)
            path = parsed.path
            if not path.startswith("/api/"):
                return self.serve_static(path)
            db = self.db()
            try:
                if path == "/api/health":
                    return self.send_json({"status": "ok", "service": "dqi-platform", "version": "1.0.0"})
                if path == "/api/bootstrap":
                    users = rows_to_dicts(db.execute("SELECT id,display_name,email,role FROM users ORDER BY id"))
                    return self.send_json({"users": users})
                user = self.current_user(db)
                if user is None:
                    return
                if path == "/api/state":
                    metrics = dict(db.execute(
                        """SELECT
                        (SELECT COUNT(*) FROM datasets) datasets,
                        (SELECT COUNT(*) FROM data_rows) rows_checked,
                        (SELECT COUNT(*) FROM issues) issues,
                        (SELECT COUNT(*) FROM issues WHERE status NOT IN ('Resolved','Closed')) open_issues,
                        (SELECT COUNT(*) FROM issues WHERE severity='Critical' AND status NOT IN ('Resolved','Closed')) critical_open,
                        (SELECT COUNT(*) FROM issues WHERE sla_breached=1 AND status NOT IN ('Resolved','Closed')) overdue"""
                    ).fetchone())
                    datasets = rows_to_dicts(db.execute("SELECT * FROM datasets ORDER BY id DESC"))
                    issues = rows_to_dicts(db.execute(
                        """SELECT i.*,q.rule_code,d.dataset_number,r.row_number
                        FROM issues i LEFT JOIN quality_rules q ON q.id=i.quality_rule_id
                        LEFT JOIN datasets d ON d.id=i.dataset_id LEFT JOIN data_rows r ON r.id=i.data_row_id
                        ORDER BY CASE i.severity WHEN 'Critical' THEN 1 WHEN 'High' THEN 2 WHEN 'Medium' THEN 3 ELSE 4 END,i.id DESC"""
                    ))
                    rules = rows_to_dicts(db.execute(
                        """SELECT q.*,COUNT(i.id) failures FROM quality_rules q
                        LEFT JOIN issues i ON i.quality_rule_id=q.id GROUP BY q.id ORDER BY q.evaluation_order"""
                    ))
                    return self.send_json({"user": dict(user), "metrics": metrics, "datasets": datasets, "issues": issues, "rules": rules})
                match = re.fullmatch(r"/api/datasets/(\d+)", path)
                if match:
                    dataset_id = int(match.group(1))
                    dataset = db.execute("SELECT * FROM datasets WHERE id=?", (dataset_id,)).fetchone()
                    if not dataset:
                        return self.send_error_json(404, "Dataset not found.")
                    data_rows = rows_to_dicts(db.execute("SELECT * FROM data_rows WHERE dataset_id=? ORDER BY row_number", (dataset_id,)))
                    issues = rows_to_dicts(db.execute(
                        """SELECT i.*,q.rule_code,r.row_number FROM issues i
                        LEFT JOIN quality_rules q ON q.id=i.quality_rule_id
                        LEFT JOIN data_rows r ON r.id=i.data_row_id WHERE i.dataset_id=? ORDER BY i.id""", (dataset_id,)
                    ))
                    runs = rows_to_dicts(db.execute(
                        """SELECT id,run_number,dataset_id,correlation_id,status,stage,started_on,ended_on,
                        rows_read,rows_created,issues_created,safe_error FROM processing_runs
                        WHERE dataset_id=? ORDER BY id DESC""", (dataset_id,)
                    ))
                    return self.send_json({"dataset": dict(dataset), "rows": data_rows, "issues": issues, "runs": runs})
                match = re.fullmatch(r"/api/issues/(\d+)", path)
                if match:
                    issue_id = int(match.group(1))
                    issue = db.execute(
                        """SELECT i.*,q.rule_code,q.name rule_name,d.dataset_number,d.dataset_name,r.row_number
                        FROM issues i LEFT JOIN quality_rules q ON q.id=i.quality_rule_id
                        LEFT JOIN datasets d ON d.id=i.dataset_id LEFT JOIN data_rows r ON r.id=i.data_row_id
                        WHERE i.id=?""", (issue_id,)
                    ).fetchone()
                    if not issue:
                        return self.send_error_json(404, "Issue not found.")
                    actions = rows_to_dicts(db.execute("SELECT * FROM remediation_actions WHERE issue_id=? ORDER BY id DESC", (issue_id,)))
                    return self.send_json({"issue": dict(issue), "actions": actions})
                return self.send_error_json(404, "API route not found.")
            finally:
                db.close()

        def do_POST(self):
            path = urlparse(self.path).path
            db = self.db()
            try:
                payload = self.read_json()
                if path == "/api/datasets":
                    user = self.require_role(db, "Contributor")
                    if user is None:
                        return
                    dataset_id = create_dataset_from_text(db, user["id"], payload, upload_folder)
                    if payload.get("action") == "submit":
                        submit_dataset(db, dataset_id, max_rows)
                    return self.send_json({"id": dataset_id}, HTTPStatus.CREATED)
                match = re.fullmatch(r"/api/datasets/(\d+)/submit", path)
                if match:
                    user = self.require_role(db, "Contributor")
                    if user is None:
                        return
                    submit_dataset(db, int(match.group(1)), max_rows)
                    return self.send_json({"ok": True})
                if path == "/api/issues/manual":
                    user = self.current_user(db)
                    if user is None:
                        return
                    if not (payload.get("title") or "").strip() or not (payload.get("description") or "").strip():
                        raise ValueError("Title and description are required.")
                    issue_id = create_manual_issue(db, user, payload)
                    return self.send_json({"id": issue_id}, HTTPStatus.CREATED)
                match = re.fullmatch(r"/api/issues/(\d+)/action", path)
                if match:
                    user = self.current_user(db)
                    if user is None:
                        return
                    update_issue(db, int(match.group(1)), user, payload.get("action", ""), payload.get("comment", ""), payload.get("assigned_to", ""))
                    return self.send_json({"ok": True})
                match = re.fullmatch(r"/api/admin/rules/(\d+)/toggle", path)
                if match:
                    user = self.require_role(db, "Administrator")
                    if user is None:
                        return
                    db.execute("UPDATE quality_rules SET enabled=CASE enabled WHEN 1 THEN 0 ELSE 1 END WHERE id=?", (int(match.group(1)),))
                    db.commit()
                    return self.send_json({"ok": True})
                if path == "/api/admin/run-sla":
                    user = self.require_role(db, "Administrator")
                    if user is None:
                        return
                    return self.send_json({"updated": mark_overdue(db)})
                return self.send_error_json(404, "API route not found.")
            except PermissionError as exc:
                db.rollback()
                self.send_error_json(HTTPStatus.FORBIDDEN, str(exc))
            except ValueError as exc:
                db.rollback()
                self.send_error_json(HTTPStatus.BAD_REQUEST, str(exc))
            except Exception as exc:
                db.rollback()
                self.send_error_json(HTTPStatus.INTERNAL_SERVER_ERROR, f"Unexpected server error: {exc}")
            finally:
                db.close()

    return DQIHandler


def make_server(host, port, database_path, upload_folder, max_rows, web_root=None):
    handler = create_handler(database_path, upload_folder, max_rows, web_root)
    return ThreadingHTTPServer((host, port), handler)


def run_server(host, port, database_path, upload_folder, max_rows):
    server = make_server(host, port, database_path, upload_folder, max_rows)
    print(f"DQI Platform is running at http://{host}:{server.server_address[1]}")
    print("Press Ctrl+C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping server.")
    finally:
        server.server_close()
