import argparse
from pathlib import Path

from dqi.database import initialize
from dqi.server import run_server


def main():
    parser = argparse.ArgumentParser(description="Data Quality Intelligence Platform local MVP")
    parser.add_argument("--host", default="127.0.0.1", help="Address to listen on")
    parser.add_argument("--port", type=int, default=5000, help="Port to listen on")
    parser.add_argument("--database", default="instance/dqi.db", help="SQLite database path")
    parser.add_argument("--uploads", default="instance/uploads", help="CSV evidence folder")
    parser.add_argument("--max-rows", type=int, default=1000, help="Maximum CSV data rows")
    args = parser.parse_args()
    Path(args.uploads).mkdir(parents=True, exist_ok=True)
    initialize(args.database).close()
    run_server(args.host, args.port, args.database, args.uploads, args.max_rows)


if __name__ == "__main__":
    main()
