import os
from datetime import date, datetime
from pathlib import Path

import pymysql
from pymysql.constants import CLIENT
from werkzeug.security import generate_password_hash

# ---- À adapter si besoin (XAMPP : root sans mot de passe par défaut) ----
DB_HOST = os.environ.get("DB_HOST", "localhost")
DB_USER = os.environ.get("DB_USER", "root")
DB_PASSWORD = os.environ.get("DB_PASSWORD", "")
DB_NAME = os.environ.get("DB_NAME", "gestion_absences")
# --------------------------------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent


def _connect(database=DB_NAME):
    return pymysql.connect(
        host=DB_HOST, user=DB_USER, password=DB_PASSWORD, database=database,
        charset="utf8mb4", cursorclass=pymysql.cursors.DictCursor,
        client_flag=CLIENT.FOUND_ROWS,
    )


def get_connection():
    return _connect()


def _adapt(sql):
    # Le DAO écrit « ? » ; MySQL attend « %s ».
    return sql.replace("?", "%s")


def _clean(row):
    # MySQL renvoie les DATE en objets date : on les remet en texte AAAA-MM-JJ.
    return {k: (v.isoformat() if isinstance(v, (date, datetime)) else v) for k, v in row.items()}


def query(sql, params=(), one=False):
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(_adapt(sql), params)
            if one:
                row = cur.fetchone()
                return _clean(row) if row else None
            return [_clean(r) for r in cur.fetchall()]
    finally:
        conn.close()


def execute(sql, params=()):
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(_adapt(sql), params)
            conn.commit()
            return cur.lastrowid, cur.rowcount
    finally:
        conn.close()


def init_db():
    # 1) Crée la base si elle n'existe pas
    conn = _connect(database=None)
    try:
        with conn.cursor() as cur:
            cur.execute(f"CREATE DATABASE IF NOT EXISTS `{DB_NAME}` "
                        "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
        conn.commit()
    finally:
        conn.close()

    # 2) Crée les tables + administrateur par défaut
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            script = (BASE_DIR / "sql" / "schema.sql").read_text(encoding="utf-8")
            for stmt in script.split(";"):
                if stmt.strip():
                    cur.execute(stmt)
            cur.execute("SELECT 1 FROM administrateur LIMIT 1")
            if not cur.fetchone():
                cur.execute(
                    "INSERT INTO administrateur (login, mot_de_passe) VALUES (%s, %s)",
                    ("admin", generate_password_hash("admin123")),
                )
        conn.commit()
    finally:
        conn.close()
