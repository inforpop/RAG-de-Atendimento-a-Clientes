"""Troca a senha de uma conta: python scripts/trocar_senha.py 000.000.100-xx"""
import sys
from getpass import getpass
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from werkzeug.security import generate_password_hash
from dados import banco
from dados.cpf import limpar

cpf = limpar(sys.argv[1] if len(sys.argv) > 1 else input("CPF: "))
if not cpf or not banco.consultar("SELECT cpf FROM usuarios WHERE cpf = %s", (cpf,)):
    sys.exit("CPF não encontrado.")
senha = getpass("Nova senha (mínimo 8 caracteres): ")
if len(senha) < 8 or senha != getpass("Repita a senha: "):
    sys.exit("Senha curta ou diferente. Nada foi alterado.")
banco.executar("UPDATE usuarios SET senha_hash = %s WHERE cpf = %s", (generate_password_hash(senha, method="pbkdf2:sha256:600000"), cpf))
print("Senha alterada.")
