"""Indexa en el perfil local los PDF elegidos por el estudiante."""

import argparse
from contextlib import closing
import hashlib
from pathlib import Path
import re
import sqlite3
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pymupdf

from esimulator.library import INDEX, KEYWORDS


SCHEMA = """
CREATE TABLE material (id TEXT PRIMARY KEY, title TEXT NOT NULL, path TEXT NOT NULL);
CREATE TABLE input_file (path TEXT PRIMARY KEY, material_id TEXT NOT NULL REFERENCES material, pages INTEGER NOT NULL);
CREATE TABLE page (id INTEGER PRIMARY KEY, material_id TEXT NOT NULL REFERENCES material, number INTEGER NOT NULL,
                   body TEXT NOT NULL, UNIQUE (material_id, number));
CREATE TABLE page_topic (topic TEXT NOT NULL, page_id INTEGER NOT NULL REFERENCES page, PRIMARY KEY (topic, page_id));
CREATE VIRTUAL TABLE page_fts USING fts5(body, tokenize='unicode61 remove_diacritics 2');
"""

# El índice es privado. Se eliminan identificadores de compra y direcciones del texto buscable.
EMAIL = re.compile(r"[\w.+-]+\s*@\s*[\w.-]+\.[a-z]{2,}", re.IGNORECASE)
WATERMARK = re.compile(r"\b(?:ES-\d{5,}|ef[0-9a-f]{6,})\b", re.IGNORECASE)


def clean(body):
    text = WATERMARK.sub("", EMAIL.sub("", body))
    return " ".join(text.replace("\u00ad", "").split())


def index(folder, database=INDEX):
    files = sorted(folder.glob("*.pdf"))
    if not files:
        raise ValueError("No hay archivos PDF en la carpeta indicada.")
    database.parent.mkdir(parents=True, exist_ok=True)
    pending = database.with_suffix(".building")
    pending.unlink(missing_ok=True)
    expressions = [(code, re.compile(rules, re.IGNORECASE)) for code, rules in KEYWORDS.items()]
    try:
        with closing(sqlite3.connect(pending)) as db:
            db.execute("PRAGMA foreign_keys = ON")
            db.executescript(SCHEMA)
            for pdf in files:
                with pymupdf.open(pdf) as document:
                    pages = [clean(page.get_text(sort=True)) for page in document]
                joined = "\n\f\n".join(pages)
                identity = hashlib.sha256(joined.encode("utf-8") if joined.strip("\n\f") else pdf.read_bytes()).hexdigest()
                is_new = db.execute("INSERT OR IGNORE INTO material VALUES (?, ?, ?)",
                                    (identity, pdf.stem, str(pdf.resolve()))).rowcount
                db.execute("INSERT INTO input_file VALUES (?, ?, ?)", (str(pdf.resolve()), identity, len(pages)))
                if is_new:
                    for number, body in enumerate(pages, 1):
                        row = db.execute("INSERT INTO page (material_id, number, body) VALUES (?, ?, ?)",
                                         (identity, number, body)).lastrowid
                        db.execute("INSERT INTO page_fts (rowid, body) VALUES (?, ?)", (row, body))
                        db.executemany("INSERT INTO page_topic VALUES (?, ?)",
                                       ((code, row) for code, pattern in expressions if pattern.search(body)))
                print(f"{pdf.name}: {len(pages)} páginas" + ("" if is_new else " · texto duplicado"))
            db.commit()
            print("Folios únicos:", db.execute("SELECT count(*) FROM page").fetchone()[0])
        pending.replace(database)
    finally:
        pending.unlink(missing_ok=True)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("carpeta", type=Path)
    arguments = cli.parse_args()
    index(arguments.carpeta)
