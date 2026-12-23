import sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import app as modulo
from dados import banco
from rag import quantico

c = modulo.app.test_client()
SENHA = modulo.SENHA_DEMO


def csrf(cli):
    cli.get("/entrar")
    with cli.session_transaction() as s: return s.get("csrf", "")


def entrar(cpf, senha=SENHA):
    cli = modulo.app.test_client()
    r = cli.post("/entrar", data={"cpf": cpf, "senha": senha, "csrf": csrf(cli)})
    cli.get("/")
    with cli.session_transaction() as s: cli.environ_base["HTTP_X_CSRF"] = s.get("csrf", "")
    return cli, r


c = entrar(modulo.cpf_demo(0))[0]                                 # gestor
cliente = entrar(modulo.formatar(modulo.cpf_demo(modulo.CLIENTE_DEMO)))[0]  # dono do pedido 11482
DE_OUTRO = banco.consultar("SELECT id FROM pedidos WHERE cliente_id <> %s AND status = 'Entregue' LIMIT 1", (modulo.CLIENTE_DEMO,))[0]["id"]


def perguntar(q, modo="classica"):
    return c.post("/api/perguntar", json={"pergunta": q, "modo": modo})


def test_base_tem_mais_de_mil_registros():
    assert banco.consultar("SELECT COUNT(*) AS n FROM atendimentos")[0]["n"] == 1500


def test_quatro_tokens_principais_nos_dois_modos():
    for q, esperado in [("Minha entrega está atrasada", "Atraso na entrega"), ("O produto veio com defeito", "Produto com defeito"),
                        ("Quero o reembolso", "Reembolso"), ("Quero trocar por outro tamanho", "Troca")]:
        for modo in ("classica", "quantica"):
            r = perguntar(q, modo).get_json()
            assert r["encontrou"] and r["categoria"] == esperado and r["fontes"]


def test_dois_motivos_na_mesma_mensagem():
    r = perguntar("Veio com defeito e quero reembolso", "quantica").get_json()
    assert any(f["titulo"].startswith("Reembolso integral") for f in r["fontes"][:2])
    assert {t["nome"] for t in r["tokens"]} == {"Produto com defeito", "Reembolso"} and len(r["blocos"]) == 4


def test_pedido_vem_do_banco():
    r = perguntar("Meu pedido 11482 está atrasado").get_json()
    assert r["pedido"]["id"] == 11482 and r["pedido"]["atraso"] > 0
    assert "aviso" in perguntar("Meu pedido 19999 está atrasado").get_json()


def test_cancelamento_segue_a_situacao_do_pedido():
    for status, titulo in (("Em separação", "Cancelar pedido ou compra antes do envio"), ("Em trânsito", "Cancelar pedido já enviado")):
        n = banco.consultar("SELECT id FROM pedidos WHERE status = %s LIMIT 1", (status,))[0]["id"]
        for modo in ("classica", "quantica"):
            assert perguntar(f"Quero cancelar o pedido {n}", modo).get_json()["fontes"][0]["titulo"] == titulo


def test_fora_do_assunto_nao_inventa():
    for q in ("Qual a capital da França?", "quem ganhou o jogo ontem"):
        for modo in ("classica", "quantica"):
            assert not perguntar(q, modo).get_json()["encontrou"]


def test_entradas_invalidas():
    assert perguntar("").status_code == 400 and perguntar("x" * 501).status_code == 400
    assert c.post("/api/perguntar", data="lixo").status_code == 400
    assert c.post("/api/perguntar", json=[1]).status_code == 400


def test_filtros_e_paginas():
    assert c.get("/api/painel?categoria=atraso&status=Resolvido").get_json()["kpis"]["total"] > 0
    assert c.get("/api/painel?categoria=' OR 1=1").get_json()["kpis"]["total"] == 1500
    r = c.get("/api/atendimentos?canal=E-mail&pagina=9999").get_json()
    assert r["pagina"] == r["paginas"] and all(l["canal"] == "E-mail" for l in r["linhas"])


def test_swap_test_bate_com_a_formula():
    rng = np.random.default_rng(1)
    a, b = rng.normal(size=(2, 64)); a /= np.linalg.norm(a); b /= np.linalg.norm(b)
    assert np.isclose(quantico.swap_test_circuito(a, b), 0.5 + (a @ b) ** 2 / 2)


def test_grover_bate_com_a_teoria():
    g = quantico.grover(1530, np.arange(8))
    t = np.arcsin(np.sqrt(8 / 2048))
    assert np.allclose(g["curva"], [np.sin((2 * i + 1) * t) ** 2 for i in range(len(g["curva"]))]) and g["sucesso"] > 0.99


def test_sem_login_nada_abre():
    anonimo = modulo.app.test_client()
    assert anonimo.get("/").headers["Location"] == "/entrar"
    assert anonimo.get("/api/pedidos").status_code == 401 and anonimo.get("/api/painel").status_code == 401
    assert anonimo.post("/nota/11482").status_code == 302 and anonimo.post("/api/perguntar", json={"pergunta": "oi oi"}).status_code == 401


def test_login_recusa_dados_errados_e_bloqueia():
    assert entrar("123.456.789-00")[1].status_code == 400
    cpf = modulo.cpf_demo(399)
    assert [entrar(cpf, "errada")[1].status_code for _ in range(6)] == [401] * 5 + [429]
    assert entrar(cpf)[1].status_code == 429


def test_post_sem_csrf_e_recusado():
    assert cliente.post("/nota/11482", headers={"X-CSRF": "falso"}).status_code == 302


def test_cliente_so_ve_o_que_e_dele():
    assert 11482 in [p["id"] for p in cliente.get("/api/pedidos").get_json()]
    assert cliente.get("/api/painel").status_code == 403 and cliente.get("/api/atendimentos").status_code == 403
    r = cliente.post("/api/perguntar", json={"pergunta": f"Meu pedido {DE_OUTRO} está atrasado"}).get_json()
    assert r["pedido"] is None and "aviso" in r and "casos" not in r
    assert cliente.post(f"/nota/{DE_OUTRO}").status_code == 404


def test_nota_fiscal_em_pdf():
    a = cliente.post("/nota/11482")
    assert a.status_code == 200 and a.data.startswith(b"%PDF") and "nota_fiscal_PED-11482.pdf" in a.headers["Content-Disposition"]
    c.post(f"/nota/{DE_OUTRO}"); cliente.post("/nota/11482")
    n = banco.consultar("SELECT numero, pedido_id FROM notas_fiscais WHERE pedido_id IN (11482, %s)", (DE_OUTRO,))
    assert len(n) == 2 and n[0]["numero"] != n[1]["numero"]
    for status in ("Cancelado", "Em separação"):
        assert c.post(f"/nota/{banco.consultar('SELECT id FROM pedidos WHERE status = %s LIMIT 1', (status,))[0]['id']}").status_code == 409


def test_chat_oferece_a_nota():
    r = cliente.post("/api/perguntar", json={"pergunta": "Preciso da nota fiscal do pedido 11482"}).get_json()
    assert r["nota"] == 11482
