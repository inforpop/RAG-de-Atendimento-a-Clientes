"""Gera sql/atendimento_mysql.sql para importar no MySQL Workbench ou phpMyAdmin."""
import sys
from pathlib import Path
RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
from dados.banco import DDL, INDICES, TABELAS
from dados.gerar import gerar


def lit(v):
    if v is None: return "NULL"
    if isinstance(v, (int, float)): return str(v)
    return "'" + str(v).replace("\\", "\\\\").replace("'", "''") + "'"


s = ["-- RAG de Atendimento a Clientes - base simulada", "SET NAMES utf8mb4;",
     "CREATE DATABASE IF NOT EXISTS atendimento CHARACTER SET utf8mb4;", "USE atendimento;", ""]
for t in TABELAS:
    s.append(f"CREATE TABLE {t} (\n  " + DDL[t].replace(", FOREIGN", ",\n  FOREIGN") + "\n) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;")
s += [i + ";" for i in INDICES]
for t, (cols, linhas) in gerar().items():
    for i in range(0, len(linhas), 200):
        s.append(f"INSERT INTO {t} ({', '.join(cols)}) VALUES\n" + ",\n".join("(" + ", ".join(map(lit, l)) + ")" for l in linhas[i:i + 200]) + ";")
(RAIZ / "sql" / "atendimento_mysql.sql").write_text("\n".join(s) + "\n", encoding="utf-8")
print("sql/atendimento_mysql.sql gerado")
