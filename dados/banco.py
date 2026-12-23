"""Acesso ao banco. Usa MySQL quando houver configuração; senão, uma cópia local em SQLite."""
import os, sqlite3, tempfile, zlib
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path
from urllib.parse import unquote, urlparse
from .gerar import gerar

TABELAS_V1 = ["clientes", "produtos", "pedidos", "atendimentos", "base_conhecimento"]
TABELAS = TABELAS_V1 + ["usuarios", "notas_fiscais"]
DDL = {
 "clientes": "id INT NOT NULL PRIMARY KEY, nome VARCHAR(80) NOT NULL, email VARCHAR(120) NOT NULL, cidade VARCHAR(60) NOT NULL, uf CHAR(2) NOT NULL",
 "produtos": "id INT NOT NULL PRIMARY KEY, nome VARCHAR(60) NOT NULL, departamento VARCHAR(40) NOT NULL, preco DECIMAL(10,2) NOT NULL",
 "pedidos": "id INT NOT NULL PRIMARY KEY, cliente_id INT NOT NULL, produto_id INT NOT NULL, valor DECIMAL(10,2) NOT NULL, data_compra DATE NOT NULL, data_prevista DATE NOT NULL, data_entrega DATE NULL, status VARCHAR(20) NOT NULL, transportadora VARCHAR(40) NOT NULL, FOREIGN KEY (cliente_id) REFERENCES clientes(id), FOREIGN KEY (produto_id) REFERENCES produtos(id)",
 "atendimentos": "id INT NOT NULL PRIMARY KEY, pedido_id INT NOT NULL, categoria VARCHAR(20) NOT NULL, canal VARCHAR(20) NOT NULL, relato TEXT NOT NULL, prioridade VARCHAR(10) NOT NULL, status VARCHAR(20) NOT NULL, solucao VARCHAR(100) NOT NULL, aberto_em DATETIME NOT NULL, fechado_em DATETIME NULL, horas_resolucao DECIMAL(8,1) NULL, valor_devolvido DECIMAL(10,2) NOT NULL, nota INT NULL, FOREIGN KEY (pedido_id) REFERENCES pedidos(id)",
 "base_conhecimento": "id INT NOT NULL PRIMARY KEY, categoria VARCHAR(20) NOT NULL, titulo VARCHAR(120) NOT NULL, conteudo TEXT NOT NULL, proximo_passo VARCHAR(255) NOT NULL, prazo VARCHAR(120) NOT NULL, base_legal VARCHAR(80) NOT NULL",
 "usuarios": "cpf CHAR(11) NOT NULL PRIMARY KEY, nome VARCHAR(80) NOT NULL, papel VARCHAR(10) NOT NULL, cliente_id INT NULL, senha_hash VARCHAR(255) NOT NULL, FOREIGN KEY (cliente_id) REFERENCES clientes(id)",
 "notas_fiscais": "numero INT NOT NULL PRIMARY KEY, serie INT NOT NULL, pedido_id INT NOT NULL UNIQUE, emitida_em DATETIME NOT NULL, FOREIGN KEY (pedido_id) REFERENCES pedidos(id)",
}
INDICES = ["CREATE INDEX ix_atend_categoria ON atendimentos (categoria)", "CREATE INDEX ix_atend_aberto ON atendimentos (aberto_em)"]


def _config_mysql():
    for var in ("JAWSDB_URL", "JAWSDB_MARIA_URL", "CLEARDB_DATABASE_URL", "MYSQL_URL"):
        if os.getenv(var):
            u = urlparse(os.environ[var])
            return dict(host=u.hostname, port=u.port or 3306, user=unquote(u.username or ""), password=unquote(u.password or ""), database=u.path.lstrip("/").split("?")[0])
    if os.getenv("MYSQL_HOST"):
        return dict(host=os.environ["MYSQL_HOST"], port=int(os.getenv("MYSQL_PORT", "3306")), user=os.getenv("MYSQL_USER", "root"),
                    password=os.getenv("MYSQL_PASSWORD", ""), database=os.getenv("MYSQL_DATABASE", "atendimento"))
    return None


MYSQL = _config_mysql()
NOME = "MySQL" if MYSQL else "MySQL simulado (SQLite local)"
# o nome muda quando os dados mudam, então a cópia local nunca fica desatualizada
_versao = zlib.crc32(b"".join((Path(__file__).parent / a).read_bytes() for a in ("banco.py", "gerar.py", "conhecimento.py", "cpf.py")))
ARQ = Path(os.getenv("SQLITE_ARQUIVO") or Path(tempfile.gettempdir()) / f"atendimento_simulado_{_versao:08x}.db")


def conectar(caminho=None):
    if MYSQL:
        import pymysql
        return pymysql.connect(**MYSQL, charset="utf8mb4", connect_timeout=8)
    return sqlite3.connect(caminho or ARQ)


def _sql(s):
    return s if MYSQL else s.replace("%s", "?")


def _limpo(v):
    if isinstance(v, Decimal): return float(v)
    if isinstance(v, datetime): return v.strftime("%Y-%m-%d %H:%M:%S")
    if isinstance(v, date): return v.isoformat()
    return v


def consultar(sql, params=()):
    con = conectar()
    try:
        cur = con.cursor()
        cur.execute(_sql(sql), tuple(params))
        cols = [c[0] for c in cur.description]
        return [dict(zip(cols, map(_limpo, linha))) for linha in cur.fetchall()]
    finally:
        con.close()


def executar(sql, params=()):
    con = conectar()
    try:
        con.cursor().execute(_sql(sql), tuple(params))
        con.commit()
    finally:
        con.close()


def erros_integridade():
    if MYSQL:
        import pymysql
        return pymysql.err.IntegrityError
    return sqlite3.IntegrityError


def _carregar(con, tabelas=TABELAS):
    cur = con.cursor()
    fim = " ENGINE=InnoDB DEFAULT CHARSET=utf8mb4" if MYSQL else ""
    for t in tabelas:
        cur.execute(f"CREATE TABLE {t} ({DDL[t]}){fim}")
    for i in INDICES if "atendimentos" in tabelas else []:
        cur.execute(i)
    for t, (cols, linhas) in gerar().items():
        if t not in tabelas: continue
        cur.executemany(_sql(f"INSERT INTO {t} ({', '.join(cols)}) VALUES ({', '.join(['%s'] * len(cols))})"), linhas)
    con.commit()


def garantir_banco():
    """Cria e carrega as tabelas só quando ainda não existem. Nunca apaga dados."""
    if MYSQL:
        con = conectar()
        try:
            cur = con.cursor()
            cur.execute("SHOW TABLES")
            existentes = {l[0] for l in cur.fetchall()} & set(TABELAS)
            if not existentes:
                _carregar(con)
                return "criado"
            if set(TABELAS_V1) <= existentes < set(TABELAS):  # base da versão sem login: só acrescenta o que falta
                _carregar(con, [t for t in TABELAS if t not in existentes])
                return "atualizado"
            if existentes != set(TABELAS):
                raise RuntimeError(f"Banco incompleto: só existem {sorted(existentes)}. Apague essas tabelas e rode de novo.")
        finally:
            con.close()
    elif not ARQ.exists():
        temp = ARQ.with_suffix(f".{os.getpid()}.tmp")
        temp.unlink(missing_ok=True)
        con = sqlite3.connect(temp)
        _carregar(con); con.close()
        os.replace(temp, ARQ)
        return "criado"
    return "existente"
