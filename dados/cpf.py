"""CPF: limpeza, validação dos dígitos e exibição mascarada."""
import re


def digitos(base9):
    n = [int(c) for c in base9]
    for _ in range(2):
        soma = sum(d * p for d, p in zip(n, range(len(n) + 1, 1, -1)))
        n.append((soma * 10 % 11) % 10)
    return "".join(map(str, n))


def limpar(texto):
    """Devolve os 11 dígitos, ou None se o CPF não for válido."""
    n = re.sub(r"\D", "", str(texto or ""))
    if len(n) != 11 or len(set(n)) == 1 or digitos(n[:9]) != n:
        return None
    return n


def formatar(n):
    return f"{n[:3]}.{n[3:6]}.{n[6:9]}-{n[9:]}"


def mascarar(n):
    return f"***.{n[3:6]}.{n[6:9]}-**"


# Contas fictícias: gestor 000.000.100-xx e clientes a partir de 000.000.101-xx
def cpf_demo(i):
    return digitos(f"{100 + i:09d}")


SENHA_DEMO = "Demo@2026"
HASH_DEMO = "pbkdf2:sha256:600000$tvEPRnln3lOhuoFZ$7fb9a4dd542253d05aaee995c12a2ec003db9ee5b76b06a1ab4cd7a5a7f41aa0"
