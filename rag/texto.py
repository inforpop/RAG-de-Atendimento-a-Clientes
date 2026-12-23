"""Preparação do texto: normalização, radicais em português e detecção de tokens."""
import re, unicodedata
from dados.conhecimento import TOKENS

PARADAS = set("""a o as os um uma uns umas de do da dos das em no na nos nas por pelo pela para pra com sem sob e ou mas que se eu ele ela me meu
minha seu sua isso isto este esta esse essa ao aos quando como onde qual quais foi ser estar esta estou sao era tem tenho ter ha ja mais muito
quero queria preciso gostaria posso pode podem fazer faco favor ola oi bom boa dia tarde noite obrigado ajuda ajudar aguardo retorno voces voce
produto pedido loja cliente informe numero""".split())
SUFIXOS = ("amentos", "imentos", "amento", "imento", "acoes", "acao", "adas", "ados", "idas", "idos", "ando", "endo", "indo", "aram", "eram", "iram",
           "ada", "ado", "ida", "ido", "ava", "ar", "er", "ir", "ou", "eu", "iu", "as", "os", "es", "a", "o", "e", "s")


def normalizar(t):
    t = unicodedata.normalize("NFKD", t.lower())
    return "".join(c for c in t if not unicodedata.combining(c))


def radical(p):
    for s in SUFIXOS:
        if p.endswith(s) and len(p) - len(s) >= 4:
            return p[:-len(s)]
    return p


def termos(t):
    r = [radical(p) for p in re.findall(r"[a-z0-9]{2,}", normalizar(t)) if p not in PARADAS]
    return r + [f"{a}_{b}" for a, b in zip(r, r[1:])]


_PADROES = {k: [re.compile(rf"\b{p}") for p in v[1]] for k, v in TOKENS.items()}


def detectar_tokens(t):
    """{categoria: [trechos encontrados]} na ordem em que aparecem no texto."""
    n, achados = normalizar(t), []
    for cat, padroes in _PADROES.items():
        ms = [m for p in padroes for m in p.finditer(n)]
        if ms:
            ms.sort(key=lambda m: m.start())
            achados.append((ms[0].start(), cat, list(dict.fromkeys(m.group() for m in ms))))
    return {cat: trechos for _, cat, trechos in sorted(achados)}


def numero_pedido(t):
    m = re.search(r"\b(?:ped\s*-?\s*)?#?(1\d{4})\b", normalizar(t))
    return int(m.group(1)) if m else None
