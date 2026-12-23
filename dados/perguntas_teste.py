"""50 perguntas escritas à mão, que não estão na base, para medir os dois modos."""
PERGUNTAS = [(c, q) for c, qs in {
 "atraso": ["Era para ter chegado sexta e até agora nada", "Cadê minha geladeira? O prazo já venceu", "O rastreamento está parado desde segunda-feira", "Quantos dias mais vou ter que esperar pela encomenda?", "O correio diz que entregou, mas aqui ninguém recebeu"],
 "defeito": ["Liguei a TV e a tela fica toda preta", "O liquidificador soltou fumaça na primeira vez que usei", "Chegou tudo amassado e com a tampa partida", "O celular desliga sozinho toda hora", "O notebook não liga de jeito nenhum"],
 "reembolso": ["Em quantos dias o estorno aparece no meu cartão?", "Quero meu dinheiro de volta", "Vocês aprovaram a restituição e o Pix não caiu", "Como solicito o ressarcimento da compra?", "O valor do reembolso inclui o frete?"],
 "troca": ["O tênis ficou apertado, tem um número maior?", "Dá para pegar outra cor no lugar dessa?", "Ganhei de presente e queria outro modelo", "Até quando posso trocar uma jaqueta?", "A calça não serviu em mim"],
 "devolucao": ["Me arrependi, posso mandar de volta?", "Comprei ontem pela internet e desisti", "Como envio o item de volta para vocês?", "Não gostei do tapete, quero devolver", "Qual o prazo para desistir de uma compra online?"],
 "errado": ["Pedi preto e mandaram branco", "Comprei seis pratos e vieram quatro", "Abri a caixa e era outro produto", "Não veio o carregador junto com o celular", "O anúncio dizia 500 litros e a geladeira tem 300"],
 "cancelamento": ["Quero cancelar antes que saia para entrega", "Fechei a compra por engano, dá para anular?", "Por que vocês cancelaram meu pedido?", "Ainda dá tempo de cancelar?", "Coloquei o endereço errado e quero cancelar tudo"],
 "cobranca": ["Meu cartão foi debitado em dobro", "A fatura veio com valor maior que o da compra", "Paguei o boleto e o site não reconhece", "Cobraram o frete que era grátis", "Tem três parcelas a mais no meu cartão"],
 "garantia": ["Quanto tempo de garantia tem a cafeteira?", "Onde encontro uma assistência autorizada?", "A garantia cobre queda no chão?", "O técnico negou o conserto gratuito", "Depois de um ano ainda tenho direito ao reparo?"],
 "nota_fiscal": ["Onde baixo a nota fiscal?", "Preciso da NF-e com o CNPJ da firma", "Meu nome saiu errado na nota", "Quero a segunda via do documento fiscal", "O DANFE não veio na caixa"],
}.items() for q in qs]
