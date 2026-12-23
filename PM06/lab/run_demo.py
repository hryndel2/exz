"""Исполняемый практикум. Не требует сети. Все таблицы создаются заново в памяти."""
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
import hashlib
import sqlite3
import vector as v


def main():
    with closing(sqlite3.connect(":memory:")) as con:
        v.setup(con)
        print("3.17  Среднее", v.mean_minutes([10,20]), "Пустая выборка", v.mean_minutes([]))
        print("3.18  Пример чтения", v.read_minutes(v.ROOT / "minutes.json"))
        raw=(v.ROOT/"before.txt").read_text(encoding="utf-8")
        query = "SELECT d.id" + raw.split("SELECT d.id",1)[1].split(";",1)[0]
        print("3.19  До", con.execute(query).fetchall())
        print("      После", v.report(con,"teacher"))
        print("3.20  Номер 101", v.find_ticket(con,"guest",101))
        try:
            v.find_ticket(con,"guest",0)
        except ValueError as exc:
            print("      Ноль отклонён.",exc)
        print("3.21  Сумма после скидки", v.discount_total(10000,3,10), "коп.")
        v.create_user(con,"teacher","ivanova","operator")
        print("3.23  Создана учётная запись", con.execute("SELECT * FROM users WHERE login='ivanova'").fetchone())
        print("      Чтение",v.find_ticket(con,"ivanova",101))
        v.close_ticket(con,"ivanova",101,"Восстановлено подключение")
        print("      После закрытия",v.find_ticket(con,"ivanova",101))
        try:
            v.create_user(con,"ivanova","other","admin")
        except PermissionError as exc:
            print("      Попытка назначения роли отклонена.",exc)
        print("      Записей other",con.execute("SELECT COUNT(*) FROM users WHERE login='other'").fetchone()[0])
        print("      Аудит",con.execute("SELECT action,result FROM audit WHERE actor='ivanova'").fetchall())
        with TemporaryDirectory() as tmp:
            p = Path(tmp)/"copy.db"
            print("3.24  Восстановлены и сверены все таблицы. Заявок",v.verified_backup(con,p))
            print("      SHA-256 временного снимка",hashlib.sha256(p.read_bytes()).hexdigest())


if __name__=="__main__":
    main()
