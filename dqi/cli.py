import argparse
from pathlib import Path

from .database import initialize
from .service import create_dataset_from_text, mark_overdue, submit_dataset


def main(argv=None):
    parser = argparse.ArgumentParser(description="DQI maintenance commands")
    parser.add_argument("--database", default="instance/dqi.db")
    parser.add_argument("--uploads", default="instance/uploads")
    parser.add_argument("--max-rows", type=int, default=1000)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("init-db").add_argument("--reset", action="store_true")
    process = sub.add_parser("process-file")
    process.add_argument("csv_path", type=Path)
    process.add_argument("--name", default="CLI Customer Master")
    sub.add_parser("run-sla")
    args = parser.parse_args(argv)

    db = initialize(args.database, reset=getattr(args, "reset", False))
    Path(args.uploads).mkdir(parents=True, exist_ok=True)
    if args.command == "init-db":
        print("Database initialized and seeded.")
    elif args.command == "process-file":
        user = db.execute("SELECT * FROM users WHERE role='Administrator' LIMIT 1").fetchone()
        payload = {
            "dataset_name": args.name,
            "source_system": "CLI",
            "business_owner": user["email"],
            "data_steward": "steward1@example.com",
            "file_name": args.csv_path.name,
            "csv_text": args.csv_path.read_text(encoding="utf-8"),
        }
        dataset_id = create_dataset_from_text(db, user["id"], payload, args.uploads)
        submit_dataset(db, dataset_id, args.max_rows)
        result = db.execute("SELECT * FROM datasets WHERE id=?", (dataset_id,)).fetchone()
        print(f"{result['dataset_number']}: {result['status']}, score={result['quality_score']}, issues={result['issue_count']}")
    elif args.command == "run-sla":
        print(f"Marked {mark_overdue(db)} issue(s) overdue.")
    db.close()


if __name__ == "__main__":
    main()
