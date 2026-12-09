import sqlite3
from pathlib import Path


def connect(database_path):
    path = Path(database_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    return db


def initialize(database_path, reset=False):
    path = Path(database_path)
    if reset and path.exists():
        path.unlink()
    first_run = not path.exists()
    db = connect(path)
    if first_run or reset:
        schema_path = Path(__file__).with_name("schema.sql")
        db.executescript(schema_path.read_text(encoding="utf-8"))
        from .seed import seed_all
        seed_all(db)
    return db
