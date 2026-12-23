"""Motor RAG: recuperação (clássica ou quântica) + resposta montada com as fontes."""
import re
import time
from datetime import date
import numpy as np
import nota_fiscal
from dados import banco
from dados.conhecimento import NOMES
from . import llm, quantico
from .texto import detectar_tokens, numero_pedido, termos

VIZINHOS = 15
BONUS_TOKEN = 0.35


class Motor:
    def __init__(self):
        self.politicas = banco.consultar("SELECT * FROM base_conhecimento ORDER BY id")
        self.casos = banco.consultar("SELECT id, categoria, relato, solucao, status, canal, aberto_em FROM atendimentos ORDER BY id")
        self.docs = [dict(tipo="politica", categoria=p["categoria"], ref=p) for p in self.politicas] + \
                    [dict(tipo="caso", categoria=c["categoria"], ref=c) for c in self.casos]
        self.np = len(self.politicas)
        self.data_base = max(c["aberto_em"] for c in self.casos)[:10]
        self.cats = list(NOMES)
        self.cat_doc = np.array([self.cats.index(d["categoria"]) for d in self.docs])
        textos = [f"{p['titulo']} {p['titulo']} {p['conteudo']}" for p in self.politicas] + [c["relato"] for c in self.casos]
        self._indexar(textos)
        self.nomes_produtos = {w for r in banco.consultar("SELECT nome FROM produtos") for w in termos(r["nome"])}

    # ---------- índice ----------
    def _indexar(self, textos):
        listas = [termos(t) for t in textos]
        df = {}
        for l in listas:
            for w in set(l): df[w] = df.get(w, 0) + 1
        vocab = [w for w, c in df.items() if c >= 2 or "_" not in w]
        self.vocab = {w: i for i, w in enumerate(vocab)}
        self.idf = np.array([np.log((1 + len(textos)) / (1 + df[w])) + 1 for w in vocab], dtype=np.float32)
        self.X = np.vstack([self._tfidf(l) for l in listas])
        # redução para 64 dimensões (6 qubits) por decomposição da matriz de Gram
        val, vec = np.linalg.eigh((self.X @ self.X.T).astype(np.float64))
        k = 2 ** quantico.QUBITS
        U, s = vec[:, -k:], np.sqrt(np.maximum(val[-k:], 1e-12))
        self.V = (self.X.T @ U) / s
        Z = self.X @ self.V
        self.Z = Z / np.maximum(np.linalg.norm(Z, axis=1, keepdims=True), 1e-9)

    def _tfidf(self, lista):
        v = np.zeros(len(self.vocab), dtype=np.float32)
        for w in lista:
            i = self.vocab.get(w)
            if i is not None: v[i] += 1
        v = np.where(v > 0, 1 + np.log(np.maximum(v, 1)), 0) * self.idf
        n = np.linalg.norm(v)
        return (v / n if n else v).astype(np.float32)

    # ---------- recuperação ----------
    def _recuperar(self, pergunta, modo, shots, rng):
        """(pontuação dos documentos, relevante?, detalhes)"""
        v = self._tfidf(termos(pergunta))
        if modo == "classica":
            s = self.X @ v
            return s, float(s.max()) >= 0.25, {}
        z = v @ self.V
        forca = float(np.linalg.norm(z))
        if forca < 1e-6:
            return np.zeros(len(self.docs)), False, {}
        z = z / forca
        exata, est = quantico.swap_test_medido(z, self.Z, shots, rng)
        return est, forca >= 0.35, {"z": z, "exata": exata}

    def _classificar(self, s, tokens):
        """Mistura o voto dos documentos vizinhos com os tokens encontrados no texto."""
        topo = np.argsort(-s)[:VIZINHOS]
        voto = np.bincount(self.cat_doc[topo], weights=s[topo], minlength=len(self.cats))
        voto = voto / voto.sum() if voto.sum() else voto
        if tokens:
            t = np.zeros(len(self.cats))
            for c, trechos in tokens.items(): t[self.cats.index(c)] = len(trechos)
            voto = 0.5 * voto + 0.5 * t / t.sum()
        return voto

    def _analisar(self, pergunta, modo, shots, rng):
        tokens = detectar_tokens(pergunta)
        s, relevante, det = self._recuperar(pergunta, modo, shots, rng)
        voto = self._classificar(s, tokens)
        ordem = np.argsort(-voto)
        cats = [self.cats[ordem[0]]] + [c for c in tokens if c != self.cats[ordem[0]] and voto[self.cats.index(c)] >= 0.2][:1]
        # políticas: similaridade + bônus para as categorias identificadas
        sp = s[:self.np] + BONUS_TOKEN * np.isin(self.cat_doc[:self.np], [self.cats.index(c) for c in cats])
        pol = np.argsort(-sp)[:3]
        # sem token, exige ao menos 2 termos conhecidos que não sejam nome de produto
        conhecidos = {w for w in termos(pergunta) if "_" not in w and w in self.vocab and w not in self.nomes_produtos}
        relevante = bool(tokens) or (relevante and len(conhecidos) >= 2)
        return tokens, s, relevante, det, voto, cats, pol, sp

    # ---------- resposta ----------
    def _pedido(self, numero, cliente_id=None):
        r = banco.consultar("""SELECT p.id, p.status, p.data_compra, p.data_prevista, p.data_entrega, p.transportadora, p.valor, pr.nome AS produto
                               FROM pedidos p JOIN produtos pr ON pr.id = p.produto_id WHERE p.id = %s AND (%s IS NULL OR p.cliente_id = %s)""", (numero, cliente_id, cliente_id))
        if not r: return None
        p, br = r[0], lambda d: "/".join(reversed(d.split("-")))
        prev, ref = date.fromisoformat(p["data_prevista"]), date.fromisoformat(p["data_entrega"] or self.data_base)
        atraso = (ref - prev).days if p["status"] in ("Entregue", "Em trânsito", "Em separação") else 0
        t = f"Pedido PED-{p['id']} ({p['produto']}): {p['status'].lower()}"
        if p["status"] != "Cancelado": t += f", com entrega prevista para {br(p['data_prevista'])}"
        if p["data_entrega"]: t += f" e realizada em {br(p['data_entrega'])}"
        t += "."
        if atraso > 0:
            t += f" {'Chegou' if p['data_entrega'] else 'Está'} com {atraso} {'dia' if atraso == 1 else 'dias'} de atraso."
        return {**p, "atraso": max(0, atraso), "texto": t, "bloqueio_nota": nota_fiscal.motivo_bloqueio(p["status"])}

    def _historico(self, cat):
        t = banco.consultar("SELECT COUNT(*) AS n, AVG(horas_resolucao) AS horas FROM atendimentos WHERE categoria = %s AND status = 'Resolvido'", (cat,))[0]
        s = banco.consultar("""SELECT solucao, COUNT(*) AS n FROM atendimentos WHERE categoria = %s AND status = 'Resolvido'
                               GROUP BY solucao ORDER BY n DESC, solucao LIMIT 1""", (cat,))
        return {"resolvidos": t["n"], "horas": round(t["horas"] or 0, 1), "solucao": s[0]["solucao"], "solucao_n": s[0]["n"]} if s else None

    def perguntar(self, pergunta, modo="classica", shots=4096, cliente_id=None):
        t0 = time.perf_counter()
        rng = np.random.default_rng()
        tokens, s, relevante, det, voto, cats, pol, sp = self._analisar(pergunta, modo, shots, rng)
        n_ped = numero_pedido(pergunta)
        pedido = self._pedido(n_ped, cliente_id) if n_ped else None
        base = {"modo": modo, "pergunta": pergunta, "pedido": pedido}
        if n_ped and not pedido:
            base["aviso"] = f"Não encontrei o pedido {n_ped}{' na sua conta' if cliente_id else ''}. Confira o número."
        if not relevante:
            blocos = [pedido["texto"]] if pedido else []
            blocos.append("Diga o que aconteceu (atraso, defeito, troca, reembolso...) para eu buscar a regra certa." if pedido else
                          "Não encontrei nada sobre isso na base de atendimento, então prefiro não responder por conta própria. Vou encaminhar para uma pessoa da equipe.")
            return {**base, "encontrou": False, "blocos": blocos, "tokens": [], "fontes": [], "casos": [], "ms": round((time.perf_counter() - t0) * 1000, 1)}

        # no cancelamento, a regra certa depende da situação real do pedido
        if pedido and "cancelamento" in cats:
            regra = {"Em separação": "Cancelar pedido ou compra antes do envio", "Cancelado": "Falta de estoque ou pagamento não aprovado pela loja"}.get(pedido["status"], "Cancelar pedido já enviado")
            for i, p in enumerate(self.politicas):
                if p["titulo"] == regra: sp[i] += 1

        # reembolso junto de outro motivo (defeito, atraso...): vale a regra do reembolso integral
        if "reembolso" in cats and len(cats) > 1:
            for i, p in enumerate(self.politicas):
                if p["titulo"].startswith("Reembolso integral"): sp[i] += 1

        principais = []
        for c in cats:  # melhor política de cada categoria identificada
            idx = [i for i in np.argsort(-sp) if self.docs[i]["categoria"] == c][0]
            principais.append(int(idx))
        fontes = principais + [int(i) for i in pol if int(i) not in principais]
        fontes = fontes[:3]
        casos, vistos = [], set()
        for i in np.argsort(-s[self.np:]):
            c = self.casos[i]
            if c["status"] == "Resolvido" and c["categoria"] in cats and c["relato"] not in vistos:
                vistos.add(c["relato"]); casos.append({**c, "score": round(float(s[self.np + i]), 3)})
            if len(casos) == 4: break

        blocos = [pedido["texto"]] if pedido else []
        for n, i in enumerate(principais, 1):
            p = self.politicas[i]
            passo = p["proximo_passo"]
            if pedido:  # o cliente já informou o número: não pedir de novo
                passo = re.sub(r"^(?:Informe|Envie|Diga) o número do pedido(?: e|,| ou)? ?(?=para|$|\.)", "Já temos o número do pedido ", passo).replace(" .", ".")
                passo = re.sub(r" e o número do pedido", "", passo)
            blocos.append(f"{p['conteudo']} [{n}]")
            blocos.append(f"Próximo passo: {passo} Prazo: {p['prazo'][0].lower() + p['prazo'][1:]}.")
        nota = None
        if pedido and "nota_fiscal" in cats:
            if pedido["bloqueio_nota"]: blocos.insert(1, pedido["bloqueio_nota"])
            else: nota = pedido["id"]
        hist = self._historico(cats[0])
        lista_fontes = [dict(n=n, titulo=self.politicas[i]["titulo"], categoria=NOMES[self.politicas[i]["categoria"]], conteudo=self.politicas[i]["conteudo"],
                             base_legal=self.politicas[i]["base_legal"], score=round(float(s[i]), 3)) for n, i in enumerate(fontes, 1)]
        gerador = "Texto montado com as políticas"
        if llm.ativo():
            novo = llm.redigir(pergunta, lista_fontes, pedido["texto"] if pedido else "", [self.politicas[i]["proximo_passo"] for i in principais])
            if novo: blocos, gerador = [novo], f"Texto redigido por {llm.MODELO}"
        r = {**base, "encontrou": True, "blocos": blocos, "gerador": gerador, "historico": hist, "categoria": NOMES[cats[0]],
             "tokens": [dict(nome=NOMES[c], trechos=t) for c, t in tokens.items()],
             "votos": [dict(nome=NOMES[c], valor=round(float(v), 3)) for c, v in sorted(zip(self.cats, voto), key=lambda x: -x[1]) if v > 0.02],
             "fontes": lista_fontes, "casos": casos, "nota": nota}
        if modo == "quantica":
            r["quantico"] = self._detalhe_quantico(s, det, shots, rng)
        r["ms"] = round((time.perf_counter() - t0) * 1000, 1)
        return r

    def _detalhe_quantico(self, s, det, shots, rng):
        topo = np.argsort(-s)[:8]
        g = quantico.grover(len(self.docs), topo)
        medidas = rng.multinomial(1024, g["prob"] / g["prob"].sum())
        p0 = quantico.swap_test_circuito(det["z"], self.Z[topo[0]])
        rot = lambda d: d["ref"]["titulo"] if d["tipo"] == "politica" else f"Atendimento {d['ref']['id']}"
        return {"shots": shots, "qubits_swap": 2 * quantico.QUBITS + 1, "p0": round(p0, 4), "fidelidade_circuito": round(2 * p0 - 1, 4),
                "topo": [dict(nome=rot(self.docs[i]), categoria=NOMES[self.docs[i]["categoria"]], estimada=round(float(s[i]), 4), exata=round(float(det["exata"][i]), 4), medidas=int(medidas[i])) for i in topo],
                "grover": {k: g[k] for k in ("qubits", "estados", "marcados", "iteracoes", "curva", "sucesso")}}

    # ---------- comparação ----------
    def comparar(self, perguntas, shots=4096):
        """Mede os dois modos com as mesmas perguntas, escritas fora da base."""
        rng = np.random.default_rng(7)
        por_cat = {c: {"classica": 0, "quantica": 0, "n": 0} for c in self.cats}
        res = {m: {"acertos": 0, "humano": 0, "ms": 0.0} for m in ("classica", "quantica")}
        for cat, q in perguntas:
            por_cat[cat]["n"] += 1
            for m in res:
                t0 = time.perf_counter()
                _, _, relevante, _, _, cats, *_ = self._analisar(q, m, shots, rng)
                res[m]["ms"] += (time.perf_counter() - t0) * 1000
                ok = relevante and cats[0] == cat
                res[m]["acertos"] += ok; por_cat[cat][m] += ok
                res[m]["humano"] += not relevante
        n = len(perguntas)
        return {"n": n, "shots": shots, "modos": {m: {"acerto": v["acertos"] / n, "humano": v["humano"] / n, "erro": (n - v["acertos"] - v["humano"]) / n, "ms": round(v["ms"] / n, 2)} for m, v in res.items()},
                "categorias": [dict(nome=NOMES[c], **v) for c, v in por_cat.items()]}
