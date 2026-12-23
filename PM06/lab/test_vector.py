"""Проверки учебных заданий 3.09 и 3.17–3.24."""
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch, mock_open
import vector as v


class Suite(unittest.TestCase):
    def setUp(self):
        self.con = sqlite3.connect(":memory:")
        self.addCleanup(self.con.close)
        v.setup(self.con)

    def test_empty(self):
        self.assertIsNone(v.mean_minutes([]))

    def test_zero_and_average(self):
        self.assertEqual(v.mean_minutes([0]), 0)
        self.assertEqual(v.mean_minutes([10, 20]), 15)

    def test_invalid_values(self):
        for x in (-1, float("inf"), True, "2", None):
            with self.assertRaises(ValueError):
                v.mean_minutes([x])

    def test_file_success(self):
        with patch("builtins.open", mock_open(read_data="[7,9]")):
            self.assertEqual(v.read_minutes("ok"), 8)

    def test_resource_closed_on_error(self):
        f = mock_open(read_data="[")
        with patch("builtins.open", f), self.assertRaises(ValueError) as ex:
            v.read_minutes("bad")
        f().__exit__.assert_called_once()
        self.assertIsNotNone(ex.exception.__cause__)

    def test_missing_file(self):
        with tempfile.TemporaryDirectory() as tmp, self.assertRaises(ValueError):
            v.read_minutes(Path(tmp)/"absent.json")

    def test_dept_with_no_tickets(self):
        self.assertEqual(v.report(self.con, "teacher"), [(1,"Склад",2),(2,"Кадры",0),(3,"Учебный отдел",0)])

    def test_invalid_number(self):
        for x in (0,-1,True,"101",1.3,2**31):
            with self.assertRaises(ValueError):
                v.find_ticket(self.con, "guest", x)

    def test_find_and_missing(self):
        self.assertEqual(v.find_ticket(self.con,"guest",101),(101,"Сеть","open"))
        self.assertIsNone(v.find_ticket(self.con,"guest",999))

    def test_discount(self):
        self.assertEqual(v.discount_total(10000,3,10),27000)
        self.assertEqual(v.discount_total(100,2,100),0)
        self.assertEqual(v.discount_total(100,2,0),200)
        self.assertEqual(v.discount_total(1,1,50),1)
        with self.assertRaises(ValueError):
            v.discount_total(10,2,101)

    def test_role_assignment(self):
        v.create_user(self.con,"teacher","ivanova","operator")
        with self.assertRaises(PermissionError):
            v.create_user(self.con,"ivanova","other","admin")
        self.assertIsNone(self.con.execute("SELECT 1 FROM users WHERE login='other'").fetchone())
        self.assertEqual(self.con.execute("SELECT result FROM audit ORDER BY id DESC LIMIT 1").fetchone()[0],"DENY")

    def test_duplicate_user(self):
        with self.assertRaises(sqlite3.IntegrityError):
            v.create_user(self.con,"teacher","guest","admin")
        self.assertEqual(self.con.execute("SELECT role FROM users WHERE login='guest'").fetchone()[0],"viewer")

    def test_close_ticket(self):
        with self.assertRaises(PermissionError):
            v.close_ticket(self.con,"guest",101,"Тест")
        with self.assertRaises(ValueError):
            v.close_ticket(self.con,"teacher",101,"   ")
        v.close_ticket(self.con,"teacher",101,"Готово")
        self.assertEqual(v.find_ticket(self.con,"teacher",101)[2],"closed")
        with self.assertRaises(LookupError):
            v.close_ticket(self.con,"teacher",101,"Снова")

    def test_unknown_user(self):
        with self.assertRaises(PermissionError):
            v.find_ticket(self.con,"unknown",101)

    def test_backup(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)/"backup.db"
            self.assertEqual(v.verified_backup(self.con, p),4)
            with self.assertRaises(FileExistsError):
                v.verified_backup(self.con,p)


if __name__ == "__main__":
    unittest.main(verbosity=2)
