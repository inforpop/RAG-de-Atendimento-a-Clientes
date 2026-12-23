"""Cria e carrega o banco configurado (roda sozinho no release do Heroku)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from dados import banco

print(f"{banco.NOME}: banco {banco.garantir_banco()}")
for t in banco.TABELAS:
    print(f"  {t}: {banco.consultar(f'SELECT COUNT(*) AS n FROM {t}')[0]['n']} registros")
