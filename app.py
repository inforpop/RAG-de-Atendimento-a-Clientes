"""RAG de Atendimento a Clientes - dashboard Flask (Computação Clássica e Computação Quântica)."""
import os
import secrets
import time
from datetime import timedelta
from functools import wraps
from flask import Flask, Response, abort, g, jsonify, redirect, render_template, request, session, url_for
from werkzeug.middleware.proxy_fix import ProxyFix
from werkzeug.security import check_password_hash
import nota_fiscal
from dados import banco
from dados.conhecimento import NOMES
from dados.cpf import HASH_DEMO, SENHA_DEMO, cpf_demo, formatar, limpar, mascarar
from dados.perguntas_teste import PERGUNTAS
from rag import llm
from rag.motor import Motor

app = Flask(__name__)
app.json.sort_keys = False
app.config.update(MAX_CONTENT_LENGTH=16 * 1024, SECRET_KEY=os.getenv("SECRET_KEY") or secrets.token_hex(32), SESSION_COOKIE_HTTPONLY=True,
                  SESSION_COOKIE_SAMESITE="Lax", SESSION_COOKIE_SECURE=bool(os.getenv("DYNO")), PERMANENT_SESSION_LIFETIME=timedelta(hours=2))
if os.getenv("DYNO"):  # atrás do roteador do Heroku
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1)
banco.garantir_banco()
motor = Motor()
comparacao = motor.comparar(PERGUNTAS)

CANAIS = ["WhatsApp", "Chat do site", "E-mail", "Telefone", "Redes sociais"]
STATUS = ["Resolvido", "Em andamento", "Aberto"]
SHOTS = [256, 1024, 4096, 16384]


DEMO = os.getenv("LOGIN_DEMO", "1") == "1"  # 0 esconde as contas de demonstração na tela de entrada
CLIENTE_DEMO = banco.consultar("SELECT cliente_id FROM pedidos WHERE id = 11482")[0]["cliente_id"]
MAX_FALHAS, ESPERA = 5, 15 * 60
falhas = {}


# ---------- login ----------
@app.before_request
def proteger():
    g.usuario = None
    if session.get("cpf"):
        r = banco.consultar("SELECT cpf, nome, papel, cliente_id FROM usuarios WHERE cpf = %s", (session["cpf"],))
        g.usuario = r[0] if r else None
    if request.endpoint in ("static", "saude"): return None
    if request.method == "POST":
        enviado = request.headers.get("X-CSRF") or request.form.get("csrf") or ""
        if not secrets.compare_digest(enviado.encode(), session.get("csrf", "-").encode()):
            if request.endpoint == "entrar": return redirect(url_for("entrar"))
            return (jsonify(erro="Sessão expirada. Entre de novo."), 401) if request.path.startswith("/api/") else redirect(url_for("entrar"))
    if g.usuario or request.endpoint == "entrar": return None
    if request.path.startswith("/api/"): return jsonify(erro="Entre com seu CPF."), 401
    return redirect(url_for("entrar"))


def csrf():
    return session.setdefault("csrf", secrets.token_urlsafe(24))


app.jinja_env.globals["csrf"] = csrf


@app.after_request
def sem_cache(r):
    if request.endpoint != "static": r.headers["Cache-Control"] = "no-store"
    r.headers["X-Frame-Options"] = "DENY"; r.headers["X-Content-Type-Options"] = "nosniff"
    return r


def so_gestor(f):
    @wraps(f)
    def dentro(*a, **k):
        return f(*a, **k) if g.usuario["papel"] == "gestor" else (jsonify(erro="Acesso restrito ao gestor."), 403)
    return dentro


def bloqueado(chave):
    agora = time.time()
    if len(falhas) > 5000: falhas.clear()
    falhas[chave] = [t for t in falhas.get(chave, []) if agora - t < ESPERA]
    return len(falhas[chave]) >= MAX_FALHAS


@app.route("/entrar", methods=["GET", "POST"])
def entrar():
    erro, codigo = "", 200
    if request.method == "GET" and g.usuario: return redirect(url_for("inicio"))
    if request.method == "POST":
        cpf = limpar(request.form.get("cpf"))
        if not cpf:
            erro, codigo = "CPF inválido. Confira os 11 números.", 400
        elif bloqueado(cpf):
            erro, codigo = "Muitas tentativas. Aguarde 15 minutos e tente de novo.", 429
        else:
            u = banco.consultar("SELECT senha_hash FROM usuarios WHERE cpf = %s", (cpf,))
            # confere um hash mesmo sem usuário, para o tempo não revelar quais CPFs existem
            certo = check_password_hash(u[0]["senha_hash"] if u else HASH_DEMO, request.form.get("senha", ""))
            if u and certo:
                falhas.pop(cpf, None); session.clear(); session["cpf"] = cpf; session.permanent = True
                return redirect(url_for("inicio"))
            falhas[cpf].append(time.time())
            erro, codigo = "CPF ou senha incorretos.", 401
    demo = [("Cliente", formatar(cpf_demo(CLIENTE_DEMO))), ("Gestor", formatar(cpf_demo(0)))] if DEMO else []
    return render_template("entrar.html", erro=erro, demo=demo, senha_demo=SENHA_DEMO, cpf=request.form.get("cpf", "")), codigo


@app.post("/sair")
def sair():
    session.clear()
    return redirect(url_for("entrar"))


# ---------- nota fiscal ----------
def pedido_permitido(pedido_id):
    p = nota_fiscal.buscar(pedido_id, None if g.usuario["papel"] == "gestor" else g.usuario["cliente_id"])
    if not p: abort(404)
    if nota_fiscal.motivo_bloqueio(p["status"]): abort(409, nota_fiscal.motivo_bloqueio(p["status"]))
    return p


@app.post("/nota/<int:pedido_id>")
def emitir_nota(pedido_id):
    p = pedido_permitido(pedido_id)
    pdf = nota_fiscal.gerar_pdf(p, nota_fiscal.emitir(pedido_id))
    return Response(pdf, mimetype="application/pdf", headers={"Content-Disposition": f'attachment; filename="nota_fiscal_PED-{pedido_id}.pdf"'})


@app.get("/api/pedidos")
def meus_pedidos():
    r = banco.consultar("""SELECT p.id, pr.nome AS produto, p.valor, p.data_compra, p.data_prevista, p.data_entrega, p.status, n.numero AS nota
                           FROM pedidos p JOIN produtos pr ON pr.id = p.produto_id LEFT JOIN notas_fiscais n ON n.pedido_id = p.id
                           WHERE p.cliente_id = %s ORDER BY p.data_compra DESC, p.id DESC""", (g.usuario["cliente_id"],))
    for p in r: p["bloqueio_nota"] = nota_fiscal.motivo_bloqueio(p["status"])
    return jsonify(r)


def filtros():
    onde, par = ["1 = 1"], []
    for campo, validos in (("categoria", NOMES), ("canal", CANAIS), ("status", STATUS)):
        v = request.args.get(campo, "")
        if v in validos:
            onde.append(f"a.{campo} = %s"); par.append(v)
    return " AND ".join(onde), par


@app.get("/")
def inicio():
    u, ex = g.usuario, {"atraso": 11482, "nota": 11490}
    if u["papel"] == "cliente":
        meus = banco.consultar("SELECT id, status, data_prevista FROM pedidos WHERE cliente_id = %s ORDER BY data_prevista DESC", (u["cliente_id"],))
        tarde = [p["id"] for p in meus if p["status"] == "Em trânsito" and p["data_prevista"] < motor.data_base]
        com_nota = [p["id"] for p in meus if p["status"] in nota_fiscal.LIBERADOS]
        ex = {"atraso": (tarde or [p["id"] for p in meus] or [""])[0], "nota": (com_nota or [""])[0]}
    return render_template("index.html", usuario=u, gestor=u["papel"] == "gestor", cpf=mascarar(u["cpf"]), exemplo=ex, categorias=NOMES, canais=CANAIS, status=STATUS, shots=SHOTS, banco=banco.NOME,
                           n_casos=len(motor.casos), n_politicas=len(motor.politicas), llm=llm.MODELO if llm.ativo() else "")


@app.post("/api/perguntar")
def perguntar():
    d = request.get_json(silent=True)
    d = d if isinstance(d, dict) else {}
    pergunta = str(d.get("pergunta") or "").strip()
    if not 2 <= len(pergunta) <= 500:
        return jsonify(erro="Escreva uma pergunta com 2 a 500 caracteres."), 400
    modo = "quantica" if d.get("modo") == "quantica" else "classica"
    shots = d.get("shots") if d.get("shots") in SHOTS else 4096
    cliente = None if g.usuario["papel"] == "gestor" else g.usuario["cliente_id"]
    r = motor.perguntar(pergunta, modo, shots, cliente)
    if cliente is not None: r.pop("casos", None)  # relatos de outros clientes só aparecem para o gestor
    return jsonify(r)


@app.get("/api/painel")
@so_gestor
def painel():
    w, p = filtros()
    q = lambda sql: banco.consultar(sql.replace("{w}", w), p)
    k = q("""SELECT COUNT(*) AS total, SUM(CASE WHEN a.status = 'Resolvido' THEN 1 ELSE 0 END) AS resolvidos, AVG(a.horas_resolucao) AS horas,
             AVG(a.nota) AS nota, SUM(a.valor_devolvido) AS devolvido FROM atendimentos a WHERE {w}""")[0]
    cats = q("""SELECT a.categoria, COUNT(*) AS n, AVG(a.horas_resolucao) AS horas, AVG(a.nota) AS nota, SUM(a.valor_devolvido) AS devolvido
                FROM atendimentos a WHERE {w} GROUP BY a.categoria ORDER BY n DESC""")
    for c in cats: c["nome"] = NOMES[c.pop("categoria")]
    return jsonify(kpis=k, categorias=cats,
                   meses=q("SELECT SUBSTR(a.aberto_em, 1, 7) AS mes, COUNT(*) AS n FROM atendimentos a WHERE {w} GROUP BY SUBSTR(a.aberto_em, 1, 7) ORDER BY mes"),
                   solucoes=q("SELECT a.solucao AS nome, COUNT(*) AS n FROM atendimentos a WHERE {w} AND a.solucao <> '' GROUP BY a.solucao ORDER BY n DESC, nome LIMIT 8"))


@app.get("/api/atendimentos")
@so_gestor
def atendimentos():
    w, p = filtros()
    por = 10
    total = banco.consultar(f"SELECT COUNT(*) AS n FROM atendimentos a WHERE {w}", p)[0]["n"]
    paginas = max(1, -(-total // por))
    pag = min(max(1, request.args.get("pagina", 1, int)), paginas)
    linhas = banco.consultar(f"""SELECT a.id, a.pedido_id, a.categoria, a.canal, a.relato, a.status, a.solucao, a.aberto_em, p.status AS st_pedido FROM atendimentos a
                                 JOIN pedidos p ON p.id = a.pedido_id WHERE {w} ORDER BY a.aberto_em DESC, a.id DESC LIMIT %s OFFSET %s""", [*p, por, (pag - 1) * por])
    for l in linhas:
        l["categoria"] = NOMES[l["categoria"]]; l["bloqueio_nota"] = nota_fiscal.motivo_bloqueio(l.pop("st_pedido"))
    return jsonify(total=total, pagina=pag, paginas=paginas, linhas=linhas)


@app.get("/api/comparacao")
def api_comparacao():
    return jsonify(comparacao)


@app.get("/saude")
def saude():
    return jsonify(ok=True, banco=banco.NOME, atendimentos=len(motor.casos))


@app.errorhandler(404)
@app.errorhandler(409)
def erro_pagina(e):
    msg = "Pedido ou página não encontrados." if e.code == 404 else e.description
    return (jsonify(erro=msg) if request.path.startswith("/api/") else render_template("erro.html", msg=msg)), e.code


if __name__ == "__main__":
    app.run(host="0.0.0.0" if os.getenv("PORT") else "127.0.0.1", port=int(os.getenv("PORT", "5000")))
