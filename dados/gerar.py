"""Gera a base simulada (sempre igual, por causa da semente fixa)."""
import random
import re
from datetime import datetime, timedelta
from .conhecimento import CONHECIMENTO
from .cpf import HASH_DEMO, cpf_demo

SEMENTE, N_ATENDIMENTOS, N_PEDIDOS_EXTRAS, N_CLIENTES = 2026, 1500, 500, 400
FIM = datetime(2026, 12, 20, 18, 0)

NOMES = "Ana Bruno Carla Daniel Elisa Fábio Gabriela Heitor Isabela João Karina Lucas Marina Nelson Olívia Paulo Queila Rafael Sônia Tiago Úrsula Vítor Wanda Yasmin Zélia Antônio Beatriz Caio Débora Eduardo".split()
SOBRENOMES = "Almeida Barbosa Cardoso Dias Esteves Fernandes Gomes Henriques Lima Martins Nogueira Oliveira Pereira Queiroz Ramos Santos Teixeira Vasconcelos Xavier Moura".split()
CIDADES = [("Rio de Janeiro", "RJ"), ("São Paulo", "SP"), ("Belo Horizonte", "MG"), ("Recife", "PE"), ("Salvador", "BA"),
           ("Curitiba", "PR"), ("Porto Alegre", "RS"), ("Fortaleza", "CE"), ("Brasília", "DF"), ("Manaus", "AM"), ("Goiânia", "GO"), ("Niterói", "RJ")]
PRODUTOS = {
    "Eletrônicos": [("smartphone", 1899), ("notebook", 3799), ("fone bluetooth", 249), ("tablet", 1299), ("smart TV", 2699), ("caixa de som", 399), ("smartwatch", 699), ("monitor", 999)],
    "Eletrodomésticos": [("geladeira", 3299), ("micro-ondas", 649), ("liquidificador", 189), ("fritadeira elétrica", 429), ("aspirador de pó", 359), ("cafeteira", 299), ("ventilador", 219), ("máquina de lavar", 2199)],
    "Moda": [("tênis", 329), ("jaqueta", 279), ("calça jeans", 169), ("vestido", 199), ("camisa social", 139), ("bota", 349), ("mochila", 189), ("relógio", 459)],
    "Casa": [("cadeira de escritório", 749), ("colchão", 1399), ("jogo de panelas", 379), ("luminária", 129), ("jogo de cama", 219), ("estante", 499), ("tapete", 259), ("mesa de jantar", 1199)],
}
CANAIS, P_CANAIS = ["WhatsApp", "Chat do site", "E-mail", "Telefone", "Redes sociais"], [38, 24, 18, 12, 8]
TRANSPORTADORAS = ["Rota Azul Log", "Entrega Já", "Expresso Litoral", "TransNorte"]
PESOS = {"atraso": 23, "defeito": 17, "reembolso": 13, "troca": 12, "devolucao": 9, "errado": 8, "cancelamento": 7, "cobranca": 5, "garantia": 4, "nota_fiscal": 2}
PESO_MES = {1: 9, 2: 6, 3: 7, 4: 7, 5: 9, 6: 8, 7: 7, 8: 8, 9: 7, 10: 8, 11: 13, 12: 14}

RELATOS = {
 "atraso": (["Meu pedido do {p} está atrasado", "O {p} que comprei ainda não chegou", "Já passou o prazo de entrega do {p}", "Estou esperando o {p} e nada de chegar", "A entrega do {p} está demorando demais"],
            ["o rastreio não atualiza há dias", "a transportadora não dá previsão", "a data prevista era semana passada", "consta como entregue, mas não recebi", "preciso dele para um presente", "ninguém informa uma nova data"]),
 "defeito": (["O {p} chegou com defeito", "Meu {p} não funciona", "O {p} parou de funcionar com poucos dias de uso", "O {p} veio quebrado", "Abri a caixa e o {p} estava danificado"],
             ["já testei em outra tomada", "a caixa estava amassada", "aparece uma peça trincada", "faz um barulho estranho", "segui o manual e nada mudou", "tenho fotos do problema"]),
 "reembolso": (["Quero o reembolso do {p}", "Pedi o estorno do {p} e ainda não caiu", "Quando recebo o dinheiro de volta do {p}", "Solicito a devolução do valor pago no {p}", "O reembolso do {p} foi aprovado e não apareceu"],
               ["paguei com Pix", "paguei no cartão de crédito", "a fatura já fechou", "já se passaram vários dias", "preciso do comprovante do estorno", "o banco diz que não recebeu nada"]),
 "troca": (["Quero trocar o {p}", "Preciso fazer a troca do {p}", "Gostaria de trocar o {p} por outro modelo", "O {p} foi presente e quero trocar", "Como faço para trocar o {p}"],
           ["o tamanho não serviu", "prefiro outra cor", "ainda está com a etiqueta", "não foi usado", "aceito pagar a diferença", "preciso do código de postagem"]),
 "devolucao": (["Quero devolver o {p}", "Me arrependi da compra do {p}", "Desisti do {p} e quero devolver", "Não gostei do {p} e quero fazer a devolução", "Como faço a devolução do {p}"],
               ["recebi há três dias", "a embalagem está fechada", "não era o que eu esperava", "preciso do código de postagem reversa", "ainda estou dentro dos 7 dias", "quem paga o frete de volta"]),
 "errado": (["Recebi um produto errado no lugar do {p}", "O {p} veio de modelo diferente do que comprei", "O pedido do {p} veio incompleto", "Faltou uma peça na caixa do {p}", "O {p} é diferente do anunciado"],
            ["a etiqueta está com outro nome", "a cor é outra", "não veio o manual nem o acessório", "quero receber o item correto", "tenho foto da caixa", "comprei dois e veio só um"]),
 "cancelamento": (["Quero cancelar o pedido do {p}", "Preciso cancelar a compra do {p}", "Solicito o cancelamento do {p}", "Dá para cancelar o {p} antes do envio", "Meu pedido do {p} foi cancelado sem aviso"],
                  ["comprei por engano", "achei mais barato", "coloquei o endereço errado", "ainda está em separação", "não preciso mais dele", "quero saber quando sai o estorno"]),
 "cobranca": (["Fui cobrado duas vezes pelo {p}", "O valor do {p} na fatura está diferente", "Apareceu uma cobrança indevida do {p}", "Paguei o boleto do {p} e não foi reconhecido", "A parcela do {p} veio com valor errado"],
              ["tenho o comprovante", "o frete foi cobrado de novo", "a compra aparece duplicada no cartão", "o pedido segue aguardando pagamento", "o desconto não foi aplicado", "quero a correção da fatura"]),
 "garantia": (["O {p} ainda está na garantia", "Preciso acionar a garantia do {p}", "Onde fica a assistência técnica do {p}", "Quero o conserto do {p} pela garantia", "Negaram a garantia do {p}"],
              ["comprei há seis meses", "não recebi laudo técnico", "a autorizada pediu a nota", "o fabricante mandou falar com a loja", "quero saber o prazo do reparo", "não houve mau uso"]),
 "nota_fiscal": (["Preciso da nota fiscal do {p}", "Não recebi a nota fiscal do {p}", "A nota fiscal do {p} veio com dado errado", "Quero a segunda via da nota do {p}", "Preciso da nota do {p} em nome da empresa"],
                 ["é para a garantia", "o endereço está incorreto", "não achei no e-mail", "o contador pediu o arquivo", "preciso do arquivo da NF-e", "é para o seguro"]),
}
FECHOS = ["", "", "Podem me ajudar?", "Aguardo retorno.", "É urgente.", "Obrigado.", "Já é a segunda vez que entro em contato."]
SOLUCOES = {  # (solução, peso, devolve dinheiro?)
 "atraso": [("Entrega realizada após contato com a transportadora", 60, 0), ("Novo envio sem custo", 20, 0), ("Reembolso integral por atraso", 20, 1)],
 "defeito": [("Substituição por produto novo", 50, 0), ("Reparo na assistência técnica", 25, 0), ("Reembolso integral por defeito", 25, 1)],
 "reembolso": [("Estorno confirmado no cartão", 50, 1), ("Reembolso por Pix", 40, 1), ("Comprovante de estorno reenviado", 10, 0)],
 "troca": [("Troca por outro tamanho ou cor", 65, 0), ("Troca por outro modelo", 25, 0), ("Vale-compra por falta de estoque", 10, 0)],
 "devolucao": [("Devolução com reembolso em 7 dias", 80, 1), ("Devolução com vale-compra", 20, 0)],
 "errado": [("Envio do produto correto", 60, 0), ("Envio da peça que faltava", 28, 0), ("Reembolso por produto errado", 12, 1)],
 "cancelamento": [("Pedido cancelado com estorno", 90, 1), ("Cliente manteve o pedido", 10, 0)],
 "cobranca": [("Estorno da cobrança em excesso", 55, 1), ("Pagamento localizado e pedido liberado", 25, 0), ("Pré-autorização removida pelo banco", 20, 0)],
 "garantia": [("Encaminhado à assistência autorizada", 60, 0), ("Reparo concluído em garantia", 30, 0), ("Garantia negada com laudo de mau uso", 10, 0)],
 "nota_fiscal": [("Segunda via enviada por e-mail", 75, 0), ("Nota fiscal corrigida", 25, 0)],
}
HORAS = {"atraso": 62, "defeito": 88, "reembolso": 74, "troca": 66, "devolucao": 58, "errado": 52, "cancelamento": 14, "cobranca": 44, "garantia": 110, "nota_fiscal": 6}


FEMININOS = {"smart TV", "caixa de som", "geladeira", "fritadeira elétrica", "cafeteira", "máquina de lavar", "jaqueta", "calça jeans",
             "camisa social", "bota", "mochila", "cadeira de escritório", "luminária", "estante", "mesa de jantar"}
SO_ELETRICO = ("tomada", "barulho", "trincada", "manual")
SO_MODA = ("tamanho", "com a etiqueta")


def _concordar(texto, nome):
    """Ajusta artigos e adjetivos quando o produto é feminino (o -> a, do -> da, quebrado -> quebrada)."""
    if nome not in FEMININOS:
        return texto
    for m, f in (("Meu", "Minha"), ("meu", "minha"), ("pelo", "pela"), ("do", "da"), ("no", "na"), ("O", "A"), ("o", "a")):
        texto = re.sub(rf"\b{m} {re.escape(nome)}", f"{f} {nome}", texto)
    for m, f in (("veio quebrado", "veio quebrada"), ("estava danificado", "estava danificada"), ("preciso dele", "preciso dela"),
                 ("mais dele", "mais dela"), ("não foi usado", "não foi usada")):
        texto = texto.replace(m, f)
    return texto


def gerar():
    """Devolve {tabela: (colunas, linhas)} na ordem certa de inserção."""
    r = random.Random(SEMENTE)
    f = lambda d: d.strftime("%Y-%m-%d %H:%M:%S")
    dia = lambda d: d.strftime("%Y-%m-%d")

    clientes = []
    for i in range(1, N_CLIENTES + 1):
        cidade, uf = r.choice(CIDADES)
        clientes.append((i, f"{r.choice(NOMES)} {r.choice(SOBRENOMES)}", f"cliente{i:04d}@example.com", cidade, uf))
    produtos, preco = [], {}
    for depto, itens in PRODUTOS.items():
        for nome, valor in itens:
            produtos.append((len(produtos) + 1, nome, depto, float(valor)))
            preco[len(produtos)] = (nome, float(valor))

    meses = list(PESO_MES)
    def data_aleatoria():
        while True:
            d = datetime(2026, r.choices(meses, list(PESO_MES.values()))[0], 1) + timedelta(days=r.randrange(31), hours=r.randrange(8, 21), minutes=r.randrange(60))
            if datetime(2026, 1, 3) <= d <= FIM:
                return d

    brutos = sorted((data_aleatoria(), r.choices(list(PESOS), list(PESOS.values()))[0]) for _ in range(N_ATENDIMENTOS))
    pedidos, atendimentos, npedido = [], [], 10000
    for i, (abertura, cat) in enumerate(brutos, 1):
        npedido += 1
        prod = r.randint(1, 16 if cat == "garantia" else len(produtos)); nome, base = preco[prod]  # 1 a 16: itens elétricos
        valor = round(base * r.uniform(.85, 1.15), 2)
        horas = max(1, round(r.gammavariate(2.2, HORAS[cat] / 2.2), 1))
        fechamento = abertura + timedelta(hours=horas)
        recente = (FIM - abertura).days < 12
        resolvido = fechamento <= FIM and r.random() > (.45 if recente else .02)
        status = "Resolvido" if resolvido else r.choices(["Em andamento", "Aberto"], [65, 35])[0]
        solucao, devolve = "", 0
        if resolvido:
            s = r.choices(SOLUCOES[cat], [x[1] for x in SOLUCOES[cat]])[0]
            solucao, devolve = s[0], s[2]
        # pedido coerente com o motivo do contato
        if cat == "atraso":
            prevista = abertura - timedelta(days=r.randint(1, 9))
            compra = prevista - timedelta(days=r.randint(5, 12))
            if devolve: entrega, sp = None, "Cancelado"
            elif resolvido: entrega, sp = fechamento, "Entregue"
            else: entrega, sp = None, "Em trânsito"
        elif cat == "cancelamento":
            compra = abertura - timedelta(days=r.randint(0, 3)); prevista = compra + timedelta(days=r.randint(5, 12)); entrega = None
            if devolve: sp = "Cancelado"
            elif resolvido and prevista < FIM: sp, entrega = "Entregue", prevista
            else: sp = "Em separação"
        else:
            entrega = abertura - timedelta(days=r.randint(100, 200) if cat == "garantia" else r.randint(1, 7))
            prevista = entrega + timedelta(days=r.randint(0, 3)); compra = entrega - timedelta(days=r.randint(3, 10)); sp = "Entregue"
        cli = r.randint(1, N_CLIENTES)
        pedidos.append((npedido, cli, prod, valor, dia(compra), dia(prevista), dia(entrega) if entrega else None, sp, r.choice(TRANSPORTADORAS)))
        ini, comp = RELATOS[cat]
        fora = SO_MODA if prod <= 16 or prod > 24 else SO_ELETRICO
        if prod > 24: fora += SO_ELETRICO[:2]
        comp = [c for c in comp if not any(x in c for x in fora)]
        texto = f"{r.choice(ini).format(p=nome)}, {r.choice(comp)}. {r.choice(FECHOS)}".strip()
        texto = _concordar(texto, nome)
        dev = 0.0
        if devolve:
            dev = round(valor * r.uniform(.08, .5), 2) if cat == "cobranca" else valor
        nota = None
        if resolvido:
            centro = 4.5 - min(horas / 90, 2.2) - (.4 if cat in ("atraso", "defeito", "cobranca") else 0)
            nota = max(1, min(5, round(r.gauss(centro, .8))))
        prioridade = "Alta" if "urgente" in texto or cat == "cobranca" else r.choices(["Alta", "Média", "Baixa"], [20, 55, 25])[0]
        atendimentos.append((i, npedido, cat, r.choices(CANAIS, P_CANAIS)[0], texto, prioridade, status, solucao,
                             f(abertura), f(fechamento) if resolvido else None, horas if resolvido else None, dev, nota))
    for _ in range(N_PEDIDOS_EXTRAS):
        npedido += 1
        prod = r.randint(1, len(produtos)); compra = data_aleatoria(); prevista = compra + timedelta(days=r.randint(5, 12))
        entrega = prevista - timedelta(days=r.randint(0, 3))
        ok = entrega <= FIM
        pedidos.append((npedido, r.randint(1, N_CLIENTES), prod, round(preco[prod][1] * r.uniform(.85, 1.15), 2), dia(compra), dia(prevista),
                        dia(entrega) if ok else None, "Entregue" if ok else ("Em trânsito" if (FIM - compra).days > 2 else "Em separação"), r.choice(TRANSPORTADORAS)))
    conhecimento = [(i, *linha) for i, linha in enumerate(CONHECIMENTO, 1)]
    usuarios = [(cpf_demo(0), "Gestor de Atendimento", "gestor", None, HASH_DEMO)] + [(cpf_demo(c[0]), c[1], "cliente", c[0], HASH_DEMO) for c in clientes]
    return {
        "clientes": (["id", "nome", "email", "cidade", "uf"], clientes),
        "produtos": (["id", "nome", "departamento", "preco"], produtos),
        "pedidos": (["id", "cliente_id", "produto_id", "valor", "data_compra", "data_prevista", "data_entrega", "status", "transportadora"], pedidos),
        "atendimentos": (["id", "pedido_id", "categoria", "canal", "relato", "prioridade", "status", "solucao", "aberto_em", "fechado_em", "horas_resolucao", "valor_devolvido", "nota"], atendimentos),
        "base_conhecimento": (["id", "categoria", "titulo", "conteudo", "proximo_passo", "prazo", "base_legal"], conhecimento),
        "usuarios": (["cpf", "nome", "papel", "cliente_id", "senha_hash"], usuarios),
    }
