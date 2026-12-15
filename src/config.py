"""Həftə 3 — ümumi konfiqurasiya."""
from __future__ import annotations

import os
from pathlib import Path

DEFAULT_ID = "2026201161"
STUDENT_NAME = "Şəbnəm Şahbazova"
STUDENT_GROUP = "656TR1"

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
OUT = ROOT / "out"
SHOTS = ROOT / "screenshots"
QUERIES = ROOT / "queries"
DOCS = ROOT / "docs"
DB = DATA / "warehouse.duckdb"

for _p in (DATA, OUT, SHOTS, DOCS):
    _p.mkdir(parents=True, exist_ok=True)


def sid() -> int:
    return int(os.getenv("STUDENT_ID", DEFAULT_ID).lstrip("M"))


def sid_str() -> str:
    return str(sid())


DOMAIN = "kinoteatr"          # sid % 4 = 1 → kinoteatr (bax: gen_w3.py çıxışı)
BRANCH_CITY = {               # filiallar generatorun seçdiyi 3 filialdır
    "Xətai": "Bakı",
    "Nəsimi": "Bakı",
    "Səbail": "Bakı",
}


def raw(name: str) -> Path:
    return DATA / f"kinoteatr_{name}_{sid_str()}.csv"


def out(name: str) -> Path:
    return OUT / name


def db_url(create: bool = False) -> str:
    """SQLAlchemy URL — DuckDB faylı."""
    return f"duckdb:///{DB.as_posix()}" + ("?access_mode=automatic" if create else "")
