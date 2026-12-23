"""Вектор 1.4.1. Учебный модуль. Python 3.10+ и SQLite из стандартной библиотеки."""
import json
import math
import re
import sqlite3
from pathlib import Path
from contextlib import closing

VERSION = "1.4.1"
ROOT = Path(__file__).resolve().parent
ROLES = {"admin": {"read", "edit", "users"}, "operator": {"read", "edit"}, "viewer": {"read"}}


def mean_minutes(values):
    """3.17. None для пустой выборки. Допустимы неотрицательные конечные числа."""
    vals = list(values)
    if not vals:
        return None
    if not all(type(v) in (int, float) and math.isfinite(v) and v >= 0 for v in vals):
        raise ValueError("Ожидаются неотрицательные длительности в минутах")
    return math.fsum(vals) / len(vals)


def read_minutes(path):
    """3.18. Загружает массив JSON. При сбое сохраняет исходную причину."""
    try:
        with open(path, encoding="utf-8") as src:
            values = json.load(src)
    except (OSError, UnicodeError, json.JSONDecodeError) as err:
        raise ValueError("Файл длительностей отсутствует или повреждён") from err
    if not isinstance(values, list):
        raise ValueError("Ожидается список")
    return mean_minutes(values)


def discount_total(price, qty, percent):
    """3.21. Сумма в целых копейках, процент целый, округление половины вверх."""
    if not all(type(v) is int for v in (price, qty, percent)):
        raise ValueError("Укажите целые числа")
    if min(price, qty) < 0 or not 0 <= percent <= 100:
        raise ValueError("Неверная цена, количество или скидка")
    subtotal = price * qty
    return (subtotal * (100 - percent) + 50) // 100


def setup(con):
    """Создать учебные таблицы и фиксированный стартовый набор только в новой БД."""
    con.executescript("""
    PRAGMA foreign_keys=ON;
    CREATE TABLE users(login TEXT PRIMARY KEY, role TEXT NOT NULL
       CHECK (role IN ('viewer','operator','admin')));
    CREATE TABLE departments(id INTEGER PRIMARY KEY, title TEXT NOT NULL);
    CREATE TABLE tickets(id INTEGER PRIMARY KEY, dept INTEGER NOT NULL REFERENCES departments(id),
        title TEXT NOT NULL, state TEXT NOT NULL CHECK(state IN ('open','closed')));
    CREATE TABLE audit(id INTEGER PRIMARY KEY, actor TEXT, action TEXT, result TEXT);
    INSERT INTO users VALUES ('teacher','admin'), ('guest','viewer');
    INSERT INTO departments VALUES (1,'Склад'), (2,'Кадры'), (3,'Учебный отдел');
    INSERT INTO tickets VALUES (101,1,'Сеть','open'), (102,1,'Печать','closed'),
        (103,2,'Камера','closed'), (104,1,'Монитор','open');
    """)


def require(con, actor, action):
    """На стенде actor передаётся тестом. В ИС его берут из проверенной сессии."""
    row = con.execute("SELECT role FROM users WHERE login=?", (actor,)).fetchone()
    ok = bool(row and action in ROLES.get(row[0], set()))
    with con:
        con.execute("INSERT INTO audit(actor,action,result) VALUES(?,?,?)",
                    (actor, action, "ALLOW" if ok else "DENY"))
    if not ok:
        raise PermissionError("Недостаточно прав")


def create_user(con, actor, login, role):
    require(con, actor, "users")
    if not re.fullmatch(r"[a-z][a-z0-9._-]{2,31}", login) or role not in ROLES:
        raise ValueError("Недопустимый логин или роль")
    with con:
        con.execute("INSERT INTO users VALUES(?,?)", (login, role))


def find_ticket(con, actor, number):
    """3.20. Принимает номер, проверяет права и тип. Значение передаётся параметром."""
    require(con, actor, "read")
    if type(number) is not int or not 1 <= number <= 2_147_483_647:
        raise ValueError("Номер должен быть целым от 1 до 2147483647")
    return con.execute("SELECT id,title,state FROM tickets WHERE id=?", (number,)).fetchone()


def close_ticket(con, actor, number, solution):
    require(con, actor, "edit")
    if type(number) is not int or number <= 0 or not isinstance(solution, str) or not solution.strip():
        raise ValueError("Нужны номер и решение")
    with con:
        cur = con.execute("UPDATE tickets SET state='closed' WHERE id=? AND state='open'", (number,))
        if cur.rowcount != 1:
            raise LookupError("Нет открытой заявки с этим номером")
        con.execute("INSERT INTO audit(actor,action,result) VALUES(?,?,?)",
                    (actor, "close " + str(number), solution.strip()))


def report(con, actor):
    require(con, actor, "read")
    return con.execute((ROOT / "report.sql").read_text(encoding="utf-8")).fetchall()


def verified_backup(con, output):
    """3.24. Новый локальный снимок, контроль целостности и пробный возврат в память."""
    output = Path(output)
    with output.open("xb"):
        pass
    with closing(sqlite3.connect(output)) as backup, closing(sqlite3.connect(":memory:")) as test:
        con.backup(backup)
        backup.backup(test)
        if test.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
            raise RuntimeError("Нарушена целостность")
        if test.execute("PRAGMA foreign_key_check").fetchall():
            raise RuntimeError("Нарушены связи")
        if list(con.iterdump()) != list(test.iterdump()):
            raise RuntimeError("Данные изменились")
        return test.execute("SELECT COUNT(*) FROM tickets").fetchone()[0]
