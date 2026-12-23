"""Локальная установка и возврат учебного модуля. Требуется Python 3.10+."""
from pathlib import Path
import re
import shutil
import subprocess
import sys

project = Path(__file__).resolve().parents[1]
src = project.parent / "lab"
stand = project / "stand"
pointer = stand / "active.txt"


def path_of(name):
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.-]{0,40}", name):
        raise SystemExit("Некорректная метка")
    return stand / name


def verify(folder):
    subprocess.run([sys.executable, "-B", "-m", "unittest", "-q", "test_vector"], cwd=folder,check=True)


def switch(current, previous):
    tmp = stand / "active.tmp"
    tmp.write_text(current+"\n"+previous+"\n", encoding="utf-8")
    tmp.replace(pointer)
    print("Активная метка",current)


def main():
    args = sys.argv[1:]
    current,old = pointer.read_text(encoding="utf-8").splitlines() if pointer.exists() else ("","")
    if args==["verify"]:
        verify(src)
    elif len(args)==2 and args[0]=="install":
        dst = path_of(args[1])
        if dst.exists():
            raise SystemExit("Метка занята")
        stand.mkdir(exist_ok=True)
        shutil.copytree(src,dst,ignore=shutil.ignore_patterns("__pycache__","*.db","*.pyc"))
        verify(dst)
        switch(args[1],current)
    elif args==["rollback"] and old:
        verify(path_of(old))
        switch(old,current)
    elif args==["run"] and current:
        subprocess.run([sys.executable, "-B", "run_demo.py"],cwd=path_of(current),check=True)
    else:
        raise SystemExit("Нужны verify, install <метка>, rollback или run. Убедитесь, что есть нужные версии.")


if __name__=="__main__":
    main()
