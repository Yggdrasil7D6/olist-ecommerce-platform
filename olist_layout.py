"""Shared Olist CSV contract, in foreign-key load order."""
import csv
from dataclasses import dataclass
from pathlib import Path

DICTIONARY = Path(__file__).resolve().parents[1] / "docs/member2/data_dictionary.csv"
STATUSES = {"approved", "canceled", "created", "delivered", "invoiced",
            "processing", "shipped", "unavailable"}


@dataclass(frozen=True)
class Field:
    source: str
    target: str
    pg_type: str
    required: bool
    key_position: int
    reference: str


@dataclass
class Table:
    name: str
    filename: str
    fields: list

    @property
    def csv_columns(self):
        return [field.source for field in self.fields]

    @property
    def key(self):
        return [f.source for f in sorted(self.fields, key=lambda f: f.key_position) if f.key_position]


def read_layout():
    tables = {}
    with DICTIONARY.open(encoding="utf-8-sig", newline="") as file:
        for row in csv.DictReader(file):
            if not row["source_column"]:
                continue
            name = row["table"]
            if name not in tables:
                tables[name] = Table(name, row["source_file"], [])
            tables[name].fields.append(Field(
                row["source_column"], row["db_column"], row["postgres_type"],
                row["nullable"] == "no", int(row["source_key_position"] or 0),
                row["foreign_key"],
            ))
    return tables


TABLES = read_layout()


def check_header(path, expected):
    with path.open(encoding="utf-8-sig", newline="") as file:
        actual = next(csv.reader(file), None)
    if actual != expected:
        raise ValueError(f"{path.name}: expected header {expected}, found {actual}.")
