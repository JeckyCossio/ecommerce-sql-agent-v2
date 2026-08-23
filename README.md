# E-commerce SQL Agent v2

Projeto de análise de um e-commerce com PostgreSQL, Python e um agente
LangChain independente de provedor de IA. O agente responde perguntas em
português, transforma cada pergunta em SQL e acessa o banco por uma única
ferramenta somente leitura.

A versão 2 mantém as proteções e os testes do projeto original, mas reduz a
quantidade de scripts e deixa o código do LangChain mais fácil de acompanhar.

## Visão geral

- banco relacional com oito tabelas, duas views e três índices;
- carga estática com 200 clientes, 50 produtos e 1.000 pedidos;
- dez consultas analíticas prontas;
- agente LangChain compatível com qualquer chat model suportado pelo framework;
- seleção de provedor e modelo pelo `.env`, sem imports específicos no agente;
- memória da conversa mantida somente durante a sessão atual do terminal;
- validação de SQL e usuário PostgreSQL somente leitura;
- limite de 100 linhas e timeout de 5 segundos por consulta;
- 31 testes unitários e de integração;
- gerador de dados opcional e totalmente removível.

## Como o agente funciona

```mermaid
flowchart LR
    U["Pergunta no terminal"] --> L["Agente LangChain + chat model"]
    L <--> M["Memória em RAM<br/>da sessão atual"]
    L --> Q["query_database"]
    Q --> S["Validação somente leitura"]
    S --> P["PostgreSQL<br/>ecommerce_reader"]
    P --> L
    L --> R["Resposta em português"]
```

O arquivo `agent/main.py` inicializa o chat model indicado por `CHAT_MODEL`,
registra somente `query_database` e envia a pergunta ao agente. O arquivo
`agent/database_tool.py` valida o SQL, executa a consulta com o usuário leitor
e devolve um resultado JSON. O agente mantém o histórico das mensagens da
sessão atual, mas não usa memória persistente, RAG ou outras ferramentas.

## Modelo de dados

```mermaid
erDiagram
    CUSTOMERS ||--o{ ORDERS : realiza
    CATEGORIES ||--o{ PRODUCTS : agrupa
    ORDERS ||--|{ ORDER_ITEMS : contem
    PRODUCTS ||--o{ ORDER_ITEMS : aparece_em
    ORDERS ||--|| PAYMENTS : recebe
    ORDERS ||--o| SHIPMENTS : possui
    ORDERS ||--o| RETURNS : pode_gerar

    CUSTOMERS {
        integer customer_id PK
        varchar name
        varchar email
        varchar city
        char state
        timestamptz created_at
    }
    CATEGORIES {
        integer category_id PK
        varchar name
    }
    PRODUCTS {
        integer product_id PK
        integer category_id FK
        varchar name
        numeric price
        integer stock_quantity
        boolean active
    }
    ORDERS {
        integer order_id PK
        integer customer_id FK
        timestamptz order_date
        varchar status
        numeric total_amount
    }
    ORDER_ITEMS {
        integer order_item_id PK
        integer order_id FK
        integer product_id FK
        integer quantity
        numeric unit_price
    }
    PAYMENTS {
        integer payment_id PK
        integer order_id FK
        varchar payment_method
        varchar payment_status
        timestamptz paid_at
    }
    SHIPMENTS {
        integer shipment_id PK
        integer order_id FK
        varchar carrier_name
        date estimated_delivery_date
        timestamptz delivered_at
    }
    RETURNS {
        integer return_id PK
        integer order_id FK
        varchar reason
        date return_date
        varchar status
    }
```

## Estrutura

```text
ecommerce-sql-agent-v2/
├── agent/
│   ├── database_tool.py
│   └── main.py
├── data_generator/
│   ├── tests/test_generate_data.py
│   ├── generate_data.py
│   ├── README.md
│   └── requirements.txt
├── database/
│   ├── business_queries.sql
│   ├── indexes.sql
│   ├── permissions.sql
│   ├── schema.sql
│   ├── seed.sql
│   └── views.sql
├── scripts/
│   ├── create_database.py
│   └── setup_database.py
├── tests/
├── .env.example
├── pyproject.toml
└── requirements.txt
```

## Instalação

### 1. Pré-requisitos

- Python 3.11 ou superior;
- PostgreSQL 17;
- acesso a um provedor de chat model suportado pelo LangChain ou a um modelo
  local compatível.

No Windows, o PostgreSQL 17 pode ser instalado pelo terminal:

```powershell
winget install PostgreSQL.PostgreSQL.17
```

Também é possível usar o instalador disponível no
[site oficial do PostgreSQL](https://www.postgresql.org/download/windows/).
A instalação convencional mantém o PostgreSQL em execução como um serviço do
Windows, então não é necessário iniciar o banco por scripts deste projeto.

### 2. Ambiente Python

Na raiz do repositório, execute:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

No Linux ou macOS, a ativação do ambiente é:

```bash
source .venv/bin/activate
```

### 3. Banco local

Crie o banco e os usuários do projeto:

```powershell
python -m scripts.create_database
```

O script pede a senha local do usuário `postgres`, gera senhas aleatórias e
cria ou atualiza:

- `ecommerce_admin`, proprietário do banco;
- `ecommerce_reader`, configurado como somente leitura;
- `ecommerce_logistica`, banco usado pelo projeto.

As novas credenciais são salvas no `.env`. A senha do usuário `postgres` não é
alterada nem gravada. O arquivo `.env` é ignorado pelo Git.

Depois aplique a estrutura, a carga, as views, os índices e as permissões:

```powershell
python -m scripts.setup_database
```

Esse comando ignora `schema.sql` quando as tabelas já existem, recarrega o
`seed.sql` e valida as contagens principais. Para um banco já configurado,
copie `.env.example` para `.env` e preencha as duas URLs manualmente.

### 4. Modelo de IA

O agente usa a fábrica genérica `init_chat_model` do LangChain. Instale somente
a integração do provedor escolhido e defina `CHAT_MODEL` no formato
`provedor:modelo`. Por exemplo, para OpenAI:

```powershell
pip install langchain-openai
```

```dotenv
CHAT_MODEL=openai:nome-do-modelo
OPENAI_API_KEY=sua_chave_aqui
```

Outras configurações possíveis:

| Provedor | Instalação | `CHAT_MODEL` | Credencial |
| --- | --- | --- | --- |
| Anthropic | `pip install langchain-anthropic` | `anthropic:nome-do-modelo` | `ANTHROPIC_API_KEY` |
| Google Gemini | `pip install langchain-google-genai` | `google_genai:nome-do-modelo` | `GOOGLE_API_KEY` |
| Ollama local | `pip install langchain-ollama` | `ollama:nome-do-modelo` | não exige chave |

O `requirements.txt` não instala nenhuma integração de modelo específica. Isso
evita acoplar o projeto a um fornecedor e permite adicionar qualquer provedor
compatível com `init_chat_model` sem alterar `agent/main.py`. Use no `.env` a
variável de credencial padrão exigida pela integração escolhida e nunca publique
esse arquivo.

## Memória da conversa

O agente usa `InMemorySaver` para manter o estado da conversa em RAM. Um
identificador novo é criado quando `python -m agent.main` começa e reutilizado
em todas as perguntas até o comando `sair`.

Essa memória tem limites intencionais:

- mensagens anteriores ficam disponíveis ao modelo somente na execução atual;
- cada nova inicialização começa com uma conversa vazia e isolada;
- nenhuma mensagem é salva no PostgreSQL, no `.env` ou em arquivos locais;
- encerrar o processo descarta todo o histórico da conversa.

## Executando o agente

```powershell
python -m agent.main
```

Exemplo:

```text
Agente de e-commerce iniciado. Digite 'sair' para encerrar.

Pergunta: Qual produto teve mais unidades vendidas?
Resposta: O Console NextPlay foi o produto mais vendido, com 96 unidades.
```

Perguntas sugeridas:

- Qual foi o faturamento total da loja?
- Quantos pedidos foram cancelados?
- Qual cliente mais gastou?
- Qual transportadora teve mais atrasos?
- Qual foi o ticket médio dos pedidos entregues?
- Qual categoria teve mais devoluções?

## Consultas prontas

`database/business_queries.sql` contém dez exemplos com `JOIN`, agregações,
subconsulta, CTE, `HAVING` e `LAG()`:

1. faturamento total;
2. faturamento mensal;
3. produtos mais vendidos;
4. clientes que mais gastaram;
5. ticket médio dos pedidos entregues;
6. pedidos por status;
7. tempo médio de entrega por estado;
8. transportadora com mais atrasos;
9. taxa de devolução por categoria;
10. comparação do faturamento com o mês anterior.

Faturamento considera apenas pagamentos com `payment_status = 'approved'`.

## Segurança das consultas

A segurança possui camadas independentes:

1. remove comentários e aceita uma única instrução SQL;
2. permite somente consultas iniciadas por `SELECT` ou `WITH`;
3. bloqueia comandos de escrita e administração, `SELECT INTO` e row locking;
4. executa `SET TRANSACTION READ ONLY` e timeout de 5 segundos;
5. devolve no máximo 100 linhas;
6. conecta como `ecommerce_reader`, sem permissão de escrita no PostgreSQL.

Essa combinação evita depender apenas do texto produzido pelo modelo. Mesmo se
uma validação da aplicação falhar, o banco mantém a barreira de somente leitura.

## Views e índices

As views são:

- `vw_order_summary`, com pedido e cliente;
- `vw_delivery_performance`, com prazo e atraso de entrega.

`database/indexes.sql` cria três índices:

- `idx_orders_order_date`;
- `idx_orders_customer_id`;
- `idx_order_items_product_id`.

Um índice funciona como o índice remissivo de um livro: ajuda a chegar a poucas
linhas sem percorrer tudo. O PostgreSQL escolhe o índice quando o filtro é
seletivo, mas pode preferir `Sequential Scan` quando precisa ler grande parte
da tabela. Isso é uma decisão normal do otimizador.

Para ver a decisão manualmente no `psql` ou em outro cliente SQL:

```sql
EXPLAIN (ANALYZE, BUFFERS)
SELECT order_id, customer_id, order_date, total_amount
FROM orders
WHERE order_date >= DATE '2025-12-01'
  AND order_date < DATE '2026-01-01';
```

Os índices continuam sendo criados por `database/indexes.sql`. Remover um
script usado apenas para demonstrar planos de execução não remove índices e não
torna as consultas mais lentas.

## Testes

Com o ambiente virtual ativado:

```powershell
pytest
```

A descoberta padrão encontra os testes do projeto e, enquanto a pasta opcional
estiver presente, os quatro testes do gerador. A suíte completa possui 31 casos
e cobre:

- diferentes provedores configurados em `CHAT_MODEL` e exatamente uma ferramenta;
- memória compartilhada dentro da sessão e isolada entre instâncias do agente;
- extração do texto devolvido pelo agente;
- consultas aceitas e bloqueadas pela validação;
- volume e reprodução dos dados gerados;
- dez consultas de negócio e duas views;
- contagens reais e bloqueio de `INSERT` pelo usuário leitor.

Os testes de integração são ignorados quando o PostgreSQL local ou o
`DATABASE_URL` não estão disponíveis.

## Gerador de dados opcional

O gerador vem incluído por padrão em `data_generator/`, junto com sua única
dependência exclusiva e seus quatro testes. O projeto principal usa diretamente
o arquivo estático `database/seed.sql` e não importa o gerador.

Instale a dependência própria apenas quando quiser gerar outra carga:

```powershell
pip install -r data_generator/requirements.txt
```

Para recriar `database/seed.sql` com a carga reproduzível padrão:

```powershell
python -m data_generator.generate_data --seed 42
```

Para remover o gerador, apague somente a pasta `data_generator/`. O
`database/seed.sql` pronto continua funcionando, o `setup_database.py` continua
carregando os dados e nenhuma outra alteração é necessária.

## Licença

Distribuído sob a licença MIT. Consulte `LICENSE`.
