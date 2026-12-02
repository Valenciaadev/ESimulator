"""Construye el catálogo público a partir de los reactivos editables."""

from contextlib import closing
import hashlib
from pathlib import Path
import sqlite3
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from esimulator.catalog import AREAS, DATA, DATABASE, SOURCES, TOPICS
from variants import variants


DEFAULT_SOURCE = {row[0]: row[4] for row in TOPICS}


def read_rows(filename):
    for line in (DATA / filename).read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#"):
            yield line


def insert_question(db, topic, fields, passage=None, origin="original"):
    skill, stem, answer, first, second, explanation, *metadata = fields
    source, style = (metadata + ["", ""])[:2]
    if not all((skill, stem, answer, first, second, explanation)):
        raise ValueError(f"Reactivo incompleto: {stem}")
    if len({answer, first, second}) != 3:
        raise ValueError(f"Opciones repetidas: {stem}")
    identity = f"{passage or ''}\n{stem}"
    question_id = hashlib.sha256(identity.encode("utf-8")).hexdigest()[:20]
    db.execute(
        "INSERT INTO question VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (
            question_id, topic, skill, "multirreactivo" if passage else style or "directo",
            passage, stem, answer, first, second, explanation, source or DEFAULT_SOURCE[topic], origin,
        ),
    )


def load_reading(db):
    entries = iter(read_rows("lectura.txt"))
    for entry in entries:
        topic, passage, title = entry[1:].split("|")
        db.execute("INSERT INTO passage VALUES (?, ?, ?, ?)", (passage, topic, title, next(entries)))
        for _ in range(3):
            insert_question(db, topic, next(entries).split("|"), passage)


def build(destination=DATABASE):
    temporary = destination.with_suffix(".building")
    temporary.unlink(missing_ok=True)
    try:
        with closing(sqlite3.connect(temporary, autocommit=True)) as db:
            db.executescript((DATA / "schema.sql").read_text(encoding="utf-8"))
            db.execute("BEGIN")
            db.executemany("INSERT INTO area VALUES (?, ?, ?)", (
                (code, area, "transversal" if code in ("L", "R") else "disciplinar")
                for code, area in AREAS.items()
            ))
            db.executemany("INSERT INTO source VALUES (?, ?, ?)", (
                (code, *source) for code, source in SOURCES.items()
            ))
            db.executemany("INSERT INTO topic VALUES (?, ?, ?, ?)", (topic[:4] for topic in TOPICS))
            for filename in ("disciplinar.txt", "redaccion.txt"):
                for entry in read_rows(filename):
                    if entry.startswith("@"):
                        topic = entry[1:]
                    else:
                        insert_question(db, topic, entry.split("|"))
            load_reading(db)
            for topic, fields in variants():
                insert_question(db, topic, fields, origin="variante")
            for topic, quota, count in db.execute("""
                SELECT t.code, t.quota, COUNT(q.id) FROM topic AS t
                LEFT JOIN question AS q ON q.topic_code = t.code GROUP BY t.code
            """):
                if count < quota:
                    raise ValueError(f"{topic}: {count} ejercicios disponibles para un cupo de {quota}")
                print(f"{topic:4} {count:3} ejercicios / {quota:2} por simulacro")
            print("Total:", db.execute("SELECT count(*) FROM question").fetchone()[0])
            db.execute("COMMIT")
        temporary.replace(destination)
    finally:
        temporary.unlink(missing_ok=True)


if __name__ == "__main__":
    build()
