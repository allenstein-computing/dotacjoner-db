"""Builds one SQLite base of grant calls from the JSON files of the collectors, and stops when a record is wrong."""

from __future__ import annotations

import argparse
import datetime
import json
import pathlib
import re
import sqlite3
import sys
from collections import Counter
from zoneinfo import ZoneInfo

HERE = pathlib.Path(__file__).parent
CALL = [
    "id", "title", "number", "funder", "beneficiary", "amount", "amount_quote", "status", "starts_at", "deadline",
    "closes_at", "period", "end_period", "term", "deadline_quote", "url", "source_id", "source_url", "fetched_at",
    "changed_at",
]  # fmt: skip
INSTITUTION = ["id", "name", "kind", "voivodeship", "city", "address", "website", "source_url", "fetched_at"]
FACETS = ["who", "where", "topic", "activity", "size", "support"]
CONTACT = re.compile(r"[\w.+-]+@[\w-]+\.\w|(?:tel\.|\+48)\s*\d", re.I)


def problems(calls: list[dict], today: str) -> list[str]:
    """Every record that would mislead a reader. An empty list means that the base may be built."""
    found = [f"{i}: repeated id" for i, n in Counter(c["id"] for c in calls).items() if n > 1]
    for c in calls:
        for field in ("deadline", "starts_at"):
            try:
                datetime.date.fromisoformat(c.get(field) or today)
            except ValueError:
                found.append(f"{c['id']}: {field} is not a date: {c[field]}")
        if not str(c.get("url")).startswith(("https://", "http://")):
            found.append(f"{c['id']}: no page of the call")
        if c.get("deadline") and not c.get("deadline_quote"):
            found.append(f"{c['id']}: a deadline without a quote")
        if c["status"] != "closed" and (c.get("deadline") or today) < today:
            found.append(f"{c['id']}: listed as {c['status']} after its deadline {c['deadline']}")
        if CONTACT.search(c.get("deadline_quote") or ""):
            found.append(f"{c['id']}: an e-mail or a phone number in the quote")
    return found


def rows(records: list[dict], columns: list[str]):
    # Spaces inside a value come from the layout of the source page.
    return [[" ".join(v.split()) if isinstance(v := r.get(k), str) else v for k in columns] for r in records]


def build(data: pathlib.Path, target: pathlib.Path) -> sqlite3.Connection:
    calls = json.loads((data / "sources/calls.json").read_text("utf-8"))
    index = json.loads((data / "sources/index.json").read_text("utf-8"))
    institutions = json.loads((data / "institutions/institutions.json").read_text("utf-8"))
    facets = json.loads((data / "facets.json").read_text("utf-8"))
    # The day of the reading, not of the build: an old copy of the data still builds.
    newest = max(datetime.datetime.fromisoformat(c["fetched_at"].replace("Z", "+00:00")) for c in calls)
    found = problems(calls, newest.astimezone(ZoneInfo("Europe/Warsaw")).date().isoformat())
    found += [f"{c['id']}: not in facets.json, run export-facets.ts again" for c in calls if c["id"] not in facets]
    if found:
        raise ValueError(f"{len(found)} problems\n" + "\n".join(found[:20]))

    target.parent.mkdir(parents=True, exist_ok=True)
    fresh = target.with_suffix(".new")
    fresh.unlink(missing_ok=True)
    db = sqlite3.connect(fresh)
    db.executescript((HERE / "schema.sql").read_text("utf-8"))

    def insert(table: str, columns: list[str], values: list) -> None:
        db.executemany(f"INSERT INTO {table} ({','.join(columns)}) VALUES ({','.join('?' * len(columns))})", values)

    names = {c["source_id"]: c["source"] for c in reversed(calls)}
    insert(
        "sources",
        ["id", "name", "list_url", "robots_txt", "fetched_at"],
        [
            [
                i,
                name,
                index.get(i, {}).get("list_url"),
                index.get(i, {}).get("robots_txt"),
                index.get(i, {}).get("fetched_at") or max(c["fetched_at"] for c in calls if c["source_id"] == i),
            ]
            for i, name in sorted(names.items())
        ],
    )
    insert("institutions", INSTITUTION, rows(institutions, INSTITUTION))
    contacts = {
        (i["id"], kind, value, purpose)
        for i in institutions
        for kind, value, purpose in [
            *(("email", e["address"], e.get("for")) for e in i.get("emails") or []),
            *(("phone", p["number"], p.get("for")) for p in i.get("phones") or []),
            *((k, v, None) for k, v in (i.get("social") or {}).items() if v),
        ]
    }
    db.executemany("INSERT OR IGNORE INTO contacts VALUES (?,?,?,?)", sorted(contacts, key=str))
    by_name = {n.casefold(): i["id"] for i in institutions for n in [i["name"], *(i.get("names") or [])]}
    insert("calls", CALL, rows(calls, CALL))
    db.executemany(
        "UPDATE calls SET institution_id = ? WHERE id = ?",
        [(by_name.get(" ".join((c["funder"] or "").split()).casefold()), c["id"]) for c in calls],
    )
    db.executemany(
        "INSERT INTO call_facets VALUES (?,?,?)",
        sorted({(c["id"], f, v) for c in calls for f in FACETS for v in facets[c["id"]][f]}),
    )
    changes = [(c["id"], x["field"], x.get("was"), c["changed_at"]) for c in calls for x in c.get("change") or []]
    db.executemany(
        "INSERT INTO changes VALUES (?,?,?,?)",
        [(i, f, w if w is None or isinstance(w, str) else json.dumps(w, ensure_ascii=False), d) for i, f, w, d in changes],
    )
    db.execute("INSERT INTO calls_search (calls_search) VALUES ('rebuild')")
    db.commit()
    broken = db.execute("PRAGMA foreign_key_check").fetchall()
    if broken:
        raise ValueError(f"broken references: {broken[:5]}")
    db.execute("VACUUM")
    fresh.replace(target)  # a failed build leaves the previous base in place
    return db


def summary(db: sqlite3.Connection) -> dict:
    one = lambda sql: db.execute(sql).fetchone()[0]  # noqa: E731
    return {
        "calls": one("SELECT count(*) FROM calls"),
        **dict(db.execute("SELECT status, count(*) FROM calls GROUP BY status ORDER BY 2 DESC")),
        "with a deadline": one("SELECT count(*) FROM calls WHERE deadline IS NOT NULL"),
        "with a quote": one("SELECT count(*) FROM calls WHERE deadline_quote IS NOT NULL"),
        "linked to an institution": one("SELECT count(*) FROM calls WHERE institution_id IS NOT NULL"),
        "sources": one("SELECT count(*) FROM sources"),
        "institutions": one("SELECT count(*) FROM institutions"),
        "contacts": one("SELECT count(*) FROM contacts"),
        "read at": one("SELECT max(fetched_at) FROM calls"),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=pathlib.Path, default=HERE / "sample", help="directory with sources/ and institutions/")
    parser.add_argument("--out", type=pathlib.Path, default=HERE / "dist/dotacjoner.sqlite")
    args = parser.parse_args()
    try:
        db = build(args.data, args.out)
    except (ValueError, OSError, sqlite3.Error) as error:
        print(f"not built: {error}", file=sys.stderr)
        return 1
    for name, value in summary(db).items():
        print(f"{name:26}{value}")
    print(f"{'file':26}{args.out} ({args.out.stat().st_size // 1024} KB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
