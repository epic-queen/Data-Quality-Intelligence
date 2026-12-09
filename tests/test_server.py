import json
import tempfile
import threading
import unittest
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from dqi.database import initialize
from dqi.server import make_server

HEADER = "CustomerID,CustomerName,Email,Phone,Country,OwnerEmail,CreatedDate"


class ServerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.database = self.root / "test.db"
        initialize(self.database, reset=True).close()
        self.server = make_server("127.0.0.1", 0, self.database, self.root / "uploads", 1000)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.base = f"http://127.0.0.1:{self.server.server_address[1]}"

    def tearDown(self):
        self.server.shutdown(); self.server.server_close(); self.thread.join(timeout=2)
        self.temp.cleanup()

    def get(self, path, user=None):
        headers = {"X-User-ID": str(user)} if user else {}
        with urlopen(Request(self.base + path, headers=headers), timeout=5) as response:
            return response.status, json.loads(response.read()) if path.startswith('/api/') else response.read()

    def post(self, path, payload, user):
        request = Request(self.base + path, data=json.dumps(payload).encode(), method="POST", headers={"Content-Type":"application/json", "X-User-ID":str(user)})
        try:
            with urlopen(request, timeout=5) as response:
                return response.status, json.loads(response.read())
        except HTTPError as exc:
            return exc.code, json.loads(exc.read())

    def test_health_and_bootstrap(self):
        status, health = self.get("/api/health")
        self.assertEqual(status, 200); self.assertEqual(health["status"], "ok")
        _, bootstrap = self.get("/api/bootstrap")
        self.assertEqual(len(bootstrap["users"]), 4)

    def test_state_requires_persona(self):
        with self.assertRaises(HTTPError) as caught:
            self.get("/api/state")
        self.assertEqual(caught.exception.code, 401)

    def test_process_valid_dataset_end_to_end(self):
        text = HEADER + "\nC1,A,a@example.com,1234567,India,steward1@example.com,2026-01-01\n"
        status, created = self.post("/api/datasets", {"dataset_name":"API Test","business_owner":"manager@example.com","file_name":"sample.csv","csv_text":text,"action":"submit"}, 1)
        self.assertEqual(status, 201)
        _, detail = self.get(f"/api/datasets/{created['id']}", 1)
        self.assertEqual(detail["dataset"]["status"], "Completed")
        self.assertEqual(detail["dataset"]["quality_score"], 100.0)

    def test_server_enforces_admin_role(self):
        status, body = self.post("/api/admin/rules/1/toggle", {}, 1)
        self.assertEqual(status, 403)
        self.assertIn("Administrator", body["error"])
        status, _ = self.post("/api/admin/rules/1/toggle", {}, 4)
        self.assertEqual(status, 200)

    def test_manual_issue_remediation_api(self):
        status, created = self.post("/api/issues/manual", {"title":"Manual","description":"Review","severity":"High"}, 1)
        self.assertEqual(status, 201)
        issue_id = created["id"]
        status, body = self.post(f"/api/issues/{issue_id}/action", {"action":"resolve","comment":""}, 2)
        self.assertEqual(status, 400)
        status, _ = self.post(f"/api/issues/{issue_id}/action", {"action":"resolve","comment":"Fixed"}, 2)
        self.assertEqual(status, 200)
        status, _ = self.post(f"/api/issues/{issue_id}/action", {"action":"verify"}, 3)
        self.assertEqual(status, 200)
        _, detail = self.get(f"/api/issues/{issue_id}", 3)
        self.assertEqual(detail["issue"]["status"], "Closed")


if __name__ == "__main__":
    unittest.main()
