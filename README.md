# RAG de Atendimento a Clientes

📞 Meus Contatos: [www.inforpop.com](https://www.inforpop.com)
📱 WhatsApp: [55 21 99961-8643](https://wa.me/5521999618643)
✉️ Email: inforpop@hotmail.com
🔗 LinkedIn: [Pedro Paulo Ribeiro](https://www.linkedin.com/in/pedro-paulo-ribeiro-pcd-1451498/)

![Qualidade, Agilidade, Simplicidade e diploma](static/anexo.png)

Responde mensagens de clientes sobre **atraso na entrega, produto com defeito, reembolso, troca, devolução, produto errado, cancelamento, cobrança indevida, garantia e nota fiscal**. A resposta sai das políticas da loja, dos dados do pedido e dos casos já resolvidos no MySQL. O dashboard em Flask tem duas abas: **Computação Clássica** e **Computação Quântica**.

## Login com CPF

| Conta de demonstração | CPF | Senha |
|---|---|---|
| Cliente | 000.000.268-24 | Demo@2026 |
| Gestor | 000.000.100-73 | Demo@2026 |

- **Cliente:** conversa com o atendimento, vê só os próprios pedidos e baixa as próprias notas.
- **Gestor:** vê o painel completo, todos os registros e as notas de qualquer pedido.
- Todos os 400 clientes têm login, com CPFs fictícios a partir de 000.000.101 e a mesma senha.
- As senhas ficam no banco como hash. Após 5 erros, o CPF espera 15 minutos (contagem por processo do servidor).
- Trocar uma senha: `python scripts/trocar_senha.py 000.000.100-73`

## Nota fiscal em PDF

O botão aparece no chat, em Meus pedidos e no painel do gestor. A nota é numerada, gravada na tabela `notas_fiscais` e liberada para pedidos em trânsito ou entregues.

É uma **demonstração, sem valor fiscal**. Uma NF-e válida exige CNPJ e inscrição estadual, certificado digital, cálculo dos impostos e autorização da SEFAZ, direto ou por um serviço emissor.

## Base simulada

| Tabela | Registros |
|---|---|
| atendimentos | 1.500 |
| pedidos | 2.000 |
| clientes | 400 |
| produtos | 32 |
| base_conhecimento | 30 |
| usuarios | 401 |
| notas_fiscais | começa vazia |

Todos os dados são fictícios.

## Rodar no computador

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows
source .venv/bin/activate       # Linux ou Mac
pip install -r requirements.txt
python app.py
```

Abra http://localhost:5000. Sem MySQL configurado, o projeto cria uma cópia da base em SQLite.

### Com MySQL

1. Importe `sql/atendimento_mysql.sql` no MySQL Workbench ou no terminal. Ele cria o banco `atendimento`:
   `mysql -u root -p --default-character-set=utf8mb4 < sql/atendimento_mysql.sql`
2. Defina as variáveis antes de iniciar o app.

Windows (Prompt de Comando):

```bat
set MYSQL_HOST=localhost
set MYSQL_USER=root
set MYSQL_PASSWORD=sua_senha
set MYSQL_DATABASE=atendimento
python app.py
```

Linux ou Mac: use `export` no lugar de `set`. O rodapé da página mostra qual banco está em uso.

## Publicar no Heroku

```bash
git init
git add .
git commit -m "RAG de Atendimento a Clientes"
heroku login
heroku create nome-do-seu-app
heroku addons:create jawsdb:kitefin
heroku config:set SECRET_KEY=uma_sequencia_longa_e_aleatoria
git push heroku HEAD:main
heroku open
```

O JawsDB é o MySQL do Heroku. As tabelas são criadas e carregadas sozinhas na publicação; se já existirem, nada é apagado. Quem publicou a versão sem login recebe só as tabelas novas.

Para gerar a chave: `python -c "import secrets; print(secrets.token_hex(32))"`. Sem ela, todos precisam entrar de novo a cada reinício.

 Sem o addon, o app funciona com a simulação em SQLite. Confira os preços do dyno e do addon antes de criar.

## Como funciona

1. **Tokens:** expressões como "não chegou" ou "dinheiro de volta" indicam o motivo. Uma mensagem pode ter dois.
2. **Recuperação:** busca as políticas e os casos mais parecidos.
   - Clássica: TF-IDF com similaridade de cosseno.
   - Quântica: o texto vira um estado de 6 qubits, o *swap test* mede a fidelidade com cada documento e a busca de Grover amplifica os 8 mais próximos.
3. **Resposta:** junta a política, o próximo passo, o prazo, o pedido e as fontes. Se nada combina, encaminha para uma pessoa em vez de inventar.

Os circuitos são **simulados em NumPy**. Não há computador quântico real nem ganho de velocidade.

## Resultado do teste

50 perguntas escritas à mão, fora da base (`dados/perguntas_teste.py`):

| | Clássica | Quântica |
|---|---|---|
| Token certo | 76% | 72% |
| Encaminhada a uma pessoa | 12% | 20% |
| Token errado | 12% | 8% |

O ponto fraco são frases que descrevem o problema sem as palavras do token, como "a tela fica toda preta". Para melhorar, acrescente expressões em `TOKENS`, no arquivo `dados/conhecimento.py`. A aba quântica varia um pouco entre execuções, porque as medições são sorteadas.

## Redação por IA (opcional)

Com `ANTHROPIC_API_KEY` definida, um modelo de linguagem redige a resposta usando só as fontes recuperadas. O uso é pago e limitado por `LLM_MAX_POR_HORA` em cada processo. Sem a chave, o texto vem das próprias políticas.

```bash
heroku config:set ANTHROPIC_API_KEY=sua_chave
```

## Antes de usar com clientes reais

- Troque a senha de todas as contas e use `LOGIN_DEMO=0` para esconder os dados de acesso da tela.
- CPF é dado pessoal: siga a LGPD, informe o uso e limite quem acessa o banco.
- Troque as políticas de `base_conhecimento` pelas da loja e revise as referências ao CDC com um advogado.

## Testes

```bash
pip install pytest
python -m pytest
```
