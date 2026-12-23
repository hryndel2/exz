"""Повтор BUG-017. Отчёт создаётся в отдельном временном каталоге или в новом пути из аргумента."""
import datetime
import html
import platform
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
from vector import mean_minutes


def legacy(values):
    return sum(values) / len(values)


def main():
    if len(sys.argv)>1 and sys.argv[1]=="--child":
        legacy([])
        return
    folder = Path(sys.argv[1]) if len(sys.argv)>1 else Path(tempfile.mkdtemp())
    if len(sys.argv)>1:
        folder.mkdir(parents=True,exist_ok=False)
    def write(name,data):
        (folder/name).write_text(data, encoding="utf-8")
    stamp = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
    env = f"{platform.system()} {platform.machine()}, Python {platform.python_version()}, SQLite {sqlite3.sqlite_version}"
    logs = []
    processes = []
    for i in range(1,4):
        proc = subprocess.run([sys.executable, "-B", "reproduce.py","--child"],
                              cwd=Path(__file__).parent,capture_output=True, text=True)
        if proc.returncode==0 or "ZeroDivisionError" not in proc.stderr:
            raise RuntimeError("Условие не воспроизведено")
        processes.append(f"{stamp} run={i} module=reports rows=0 exit={proc.returncode}")
        trace = proc.stderr.replace(str(Path(__file__).resolve().parent),"<lab>")
        logs.append(f"{stamp} ERROR request=R-017-{i} version=1.4.0 rows=0\n{trace}")
    new = "Нет данных" if mean_minutes([]) is None else "Ошибка"
    write("app.log","\n".join(logs)+f"\n{stamp} INFO version=1.4.1 rows=0 result={new}\n")
    write("process.log",env+"\nЖурнал дочерних процессов, собранный средствами Python.\n"+"\n".join(processes)+"\n")
    write("error.html",f"""<!doctype html><html lang="ru"><meta charset="utf-8">
<title>Вектор — BUG-017</title><style>body{{margin:0;background:#f0f5f8;font:17px Arial;color:#15304a}}
header{{background:#132f48;padding:20px 6%;color:white;font-weight:bold}}main{{margin:28px auto;width:88%}}section{{padding:19px 25px;background:white;border-left:5px solid #c33b36;margin:18px 0}}
section+section{{border-color:#008675}}h1{{font-size:28px}}h2{{margin:0 0 12px;font-size:21px}}p{{margin:10px 0}}
small{{color:#465f77}}code{{color:#9e2520}}</style><header>ВЕКТОР　 /　Отчёты　 /　Контрольная проверка</header>
<main><small>BUG-017　　 {stamp}　　 Учебный запуск</small><h1>Среднее время решения</h1>
<section><h2>1.4.0　 Отчёт не сформирован</h2><p>За период нет закрытых заявок. Сбой воспроизведён {len(logs)} раза из 3.</p>
<code>{html.escape(trace.strip().splitlines()[-1])}</code></section><section><h2>1.4.1　 {new}</h2>
<p>Закрытых заявок — 0. Для проверки выбраны те же условия.</p></section><small>{env}</small></main></html>""")
    print(folder)


if __name__=="__main__":
    main()
