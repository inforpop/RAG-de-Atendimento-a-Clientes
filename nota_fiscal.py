"""Nota fiscal de DEMONSTRAÇÃO em PDF. Não é NF-e: não vai à SEFAZ e não tem valor fiscal."""
import random
import time
from datetime import datetime, timedelta, timezone
from io import BytesIO
from xml.sax.saxutils import escape
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from dados import banco
from dados.cpf import formatar

LIBERADOS = ("Entregue", "Em trânsito")  # a nota sai quando o pedido é despachado
EMITENTE = ("Loja Demonstração Ltda. (empresa fictícia)", "CNPJ 00.000.000/0000-00", "Rio de Janeiro, RJ")
PETROLEO, LINHA, CLARO = colors.HexColor("#143f55"), colors.HexColor("#c3cdd2"), colors.HexColor("#eef2f4")


def motivo_bloqueio(status):
    if status in LIBERADOS: return ""
    return "Pedido cancelado não tem nota fiscal." if status == "Cancelado" else "A nota fiscal é emitida quando o pedido é despachado."


def emitir(pedido_id):
    """Registra a nota na primeira vez; depois devolve sempre a mesma."""
    for _ in range(30):
        r = banco.consultar("SELECT numero, serie, emitida_em FROM notas_fiscais WHERE pedido_id = %s", (pedido_id,))
        if r: return r[0]
        numero = banco.consultar("SELECT COALESCE(MAX(numero), 0) + 1 AS n FROM notas_fiscais")[0]["n"]
        agora = datetime.now(timezone(timedelta(hours=-3))).strftime("%Y-%m-%d %H:%M:%S")
        try:
            banco.executar("INSERT INTO notas_fiscais (numero, serie, pedido_id, emitida_em) VALUES (%s, %s, %s, %s)", (numero, 1, pedido_id, agora))
        except banco.erros_integridade():
            time.sleep(random.uniform(.005, .05))  # outra emissão pegou o número ou o pedido: consulta de novo
    raise RuntimeError("Não foi possível numerar a nota fiscal.")


def buscar(pedido_id, cliente_id=None):
    sql = """SELECT p.id, p.valor, p.data_compra, p.data_prevista, p.data_entrega, p.status, p.transportadora, pr.id AS produto_id, pr.nome AS produto,
             pr.departamento, c.nome, c.email, c.cidade, c.uf, u.cpf FROM pedidos p JOIN produtos pr ON pr.id = p.produto_id
             JOIN clientes c ON c.id = p.cliente_id JOIN usuarios u ON u.cliente_id = c.id WHERE p.id = %s"""
    par = [pedido_id]
    if cliente_id is not None:
        sql += " AND p.cliente_id = %s"; par.append(cliente_id)
    r = banco.consultar(sql, par)
    return r[0] if r else None


def gerar_pdf(p, nota):
    br = lambda d: "/".join(reversed(d[:10].split("-")))
    reais = "R$ " + f"{p['valor']:,.2f}".replace(",", "_").replace(".", ",").replace("_", ".")
    base = ParagraphStyle("b", fontName="Helvetica", fontSize=10, leading=14, textColor=colors.HexColor("#17252d"))
    rot = ParagraphStyle("r", parent=base, fontSize=8.5, leading=12, textColor=colors.HexColor("#56666f"))
    tit = ParagraphStyle("t", parent=base, fontName="Helvetica-Bold", fontSize=11, leading=15, spaceBefore=12, spaceAfter=5, textColor=PETROLEO)
    dir_ = ParagraphStyle("d", parent=base, alignment=2)
    campo = lambda r, v: [Paragraph(escape(r), rot), Paragraph(escape(str(v)), base)]
    grade = TableStyle([("BOX", (0, 0), (-1, -1), .6, LINHA), ("INNERGRID", (0, 0), (-1, -1), .6, LINHA), ("VALIGN", (0, 0), (-1, -1), "TOP"),
                        ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 6)])
    L = 174 * mm - 12  # largura útil: página menos margens e respiro interno

    def fundo(c, doc):
        c.saveState()
        c.setFillColor(PETROLEO); c.rect(0, A4[1] - 34 * mm, A4[0], 34 * mm, stroke=0, fill=1)
        c.setFillColor(colors.white); c.setFont("Helvetica-Bold", 19); c.drawString(18 * mm + 6, A4[1] - 16 * mm, "Nota fiscal de demonstração")
        c.setFont("Helvetica", 10.5); c.drawString(18 * mm + 6, A4[1] - 24 * mm, "Documento simulado, SEM VALOR FISCAL. Não foi enviado à SEFAZ.")
        c.setFillColor(colors.HexColor("#e6ebee")); c.setFont("Helvetica-Bold", 46)
        c.translate(A4[0] / 2, 48 * mm); c.rotate(14); c.drawCentredString(0, 0, "SEM VALOR FISCAL")
        c.restoreState(); c.saveState()
        c.setFillColor(colors.HexColor("#56666f")); c.setFont("Helvetica", 8.5)
        c.drawString(18 * mm + 6, 16 * mm, "Sistema: RAG de Atendimento a Clientes, por Pedro Paulo Ribeiro")
        c.drawString(18 * mm + 6, 11.5 * mm, "www.inforpop.com | WhatsApp 55 21 99961-8643 | inforpop@hotmail.com")
        c.restoreState()

    itens = Table([["Código", "Produto", "Departamento", "Qtd.", "Valor unitário", "Total"],
                   [str(p["produto_id"]), Paragraph(escape(p["produto"].capitalize()), base), Paragraph(escape(p["departamento"]), base), "1", Paragraph(reais, dir_), Paragraph(reais, dir_)],
                   ["", "", "", "", Paragraph("<b>Total da nota</b>", dir_), Paragraph(f"<b>{reais}</b>", dir_)]],
                  colWidths=[L * x for x in (.09, .28, .21, .06, .18, .18)])
    itens.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), CLARO), ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"), ("FONTSIZE", (0, 0), (-1, -1), 9.5),
                               ("ALIGN", (4, 0), (5, 0), "RIGHT"), ("LINEBELOW", (0, 0), (-1, -1), .6, LINHA), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                               ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 7)]))
    hist = [
        Table([[campo("Número", f"{nota['numero']:06d}"), campo("Série", nota["serie"]), campo("Emissão", f"{br(nota['emitida_em'])} {nota['emitida_em'][11:16]}"), campo("Pedido", f"PED-{p['id']}")]], colWidths=[L / 4] * 4, style=grade),
        Paragraph("Emitente", tit),
        Table([[campo("Razão social", EMITENTE[0]), campo("CNPJ", EMITENTE[1][5:]), campo("Município", EMITENTE[2])]], colWidths=[L * .5, L * .25, L * .25], style=grade),
        Paragraph("Destinatário", tit),
        Table([[campo("Nome", p["nome"]), campo("CPF", formatar(p["cpf"]))], [campo("E-mail", p["email"]), campo("Município", f"{p['cidade']}, {p['uf']}")]], colWidths=[L * .6, L * .4], style=grade),
        Paragraph("Produtos", tit), itens,
        Paragraph("Transporte", tit),
        Table([[campo("Transportadora", p["transportadora"]), campo("Data da compra", br(p["data_compra"])), campo("Entrega", br(p["data_entrega"]) if p["data_entrega"] else f"Prevista para {br(p['data_prevista'])}")]], colWidths=[L / 3] * 3, style=grade),
        Paragraph("Informações", tit),
        Paragraph("Impostos não calculados. Uma NF-e válida depende de certificado digital da empresa e de autorização da SEFAZ.", base),
    ]
    saida = BytesIO()
    SimpleDocTemplate(saida, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=42 * mm, bottomMargin=20 * mm,
                      title=f"Nota fiscal de demonstração PED-{p['id']}", author="Pedro Paulo Ribeiro").build(hist, onFirstPage=fundo, onLaterPages=fundo)
    return saida.getvalue()
