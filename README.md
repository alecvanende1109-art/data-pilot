# Data Pilot: análise de vendas com um agente de IA

Painel de vendas em Python que também conversa. Você pergunta em português, e um agente de IA responde com as métricas que o código calculou.

> **Regra do projeto:** o Python calcula, a IA só explica. O modelo nunca faz conta: ele escolhe qual função chamar, o Python executa e devolve o número. Por isso dá para usar um modelo gratuito sem risco de número inventado.

Projeto final do bootcamp **Santander: Dados com Python e IA** (DIO).

![Painel de vendas](docs/prints/painel.png)

## O que o Data Pilot faz

A aplicação tem dois menus na barra lateral.

- **Painel:** cards de receita total, pedidos, ticket médio, receita média por cliente, clientes únicos e taxa de cancelamento. Também tem um gráfico de receita por mês e um ranking das 5 cidades que mais vendem. Tudo pode ser filtrado por categoria.
- **Conversa:** um chat em que o modelo escolhe sozinho a ferramenta certa para cada pergunta, como "Qual foi a receita total?" ou "Quanto vendemos no primeiro trimestre?". Embaixo de cada resposta aparece a ferramenta usada, para você conferir de onde veio o número.

![Painel filtrado por Eletrônicos](docs/prints/painel_eletronicos.png)

## De onde vêm os dados

`data/raw/sales.csv` é uma planilha de vendas de uma loja online fictícia, com 1.236 linhas de pedidos de 2025. Ela é **sintética**, gerada por `scripts/gerar_dados.py` com semente fixa, e imita os problemas de uma exportação real:

- datas em dois formatos (`2025-03-10 14:00` e `10/03/2025 14:00`);
- status escrito de vários jeitos (`concluido`, `Concluído`, `CONCLUIDO`, ` concluído `);
- cerca de 3% de linhas duplicadas.

Colunas: `order_id`, `order_date`, `customer_id`, `city`, `category`, `product`, `quantity`, `unit_price`, `status`.

## Como funciona, em camadas

| Camada | Arquivo | O que faz |
|---|---|---|
| 1. Preparação | `src/preparacao.py` | Converte datas, padroniza o status, remove duplicados e cria `revenue`. Salva `data/processed/sales_clean.csv` com `;` como separador e vírgula como decimal, e lê de volta do mesmo jeito. |
| 2. Métricas | `src/metricas.py` | Uma função por pergunta de negócio, sempre sobre pedidos concluídos. A taxa de cancelamento é a exceção, porque considera todos os pedidos. |
| 3. Painel | `app.py` | Cards e filtro no Streamlit, gráficos no Plotly. |
| 4. Ferramentas | `src/ferramentas.py` | Descreve cada função com nome, descrição e parâmetros, e executa a ferramenta que o modelo pedir pelo nome. |
| 5. Agente | `src/agente.py` | Laço de function calling com o OpenRouter, sem framework de agentes. |

Na preparação, as 1.236 linhas brutas viram 1.200 pedidos únicos: 905 concluídos, 183 cancelados e 112 pendentes.

## Ferramentas que o modelo pode chamar

| Ferramenta | Parâmetros | Retorna |
|---|---|---|
| `receita_total` | `categoria` (opcional) | Faturamento dos pedidos concluídos |
| `total_pedidos` | `categoria` (opcional) | Número de pedidos concluídos |
| `ticket_medio` | `categoria` (opcional) | Receita ÷ pedidos |
| `clientes_unicos` | `categoria` (opcional) | Clientes com ao menos um pedido concluído |
| `taxa_cancelamento` | `categoria` (opcional) | % de pedidos cancelados |
| `receita_por_mes` | `categoria` (opcional) | Receita de cada mês |
| `receita_media_por_cliente` ⭐ | `categoria` (opcional) | Receita ÷ clientes únicos |
| `top_cidades` ⭐ | `n`, `categoria` (opcionais) | Ranking das cidades por receita |
| `resumo_periodo` ⭐ | `data_inicio`, `data_fim`, `categoria` | Receita, pedidos e ticket médio entre duas datas |

O parâmetro `categoria` é um `enum` com as cinco categorias da loja. Assim o modelo não inventa um nome de categoria que não existe.

## Melhorias escolhidas

Fiz três das quatro melhorias sugeridas, mais o portfólio:

1. **Métrica nova: receita média por cliente.** Aparece como card no painel e como ferramenta no chat. A descrição da ferramenta deixa clara a diferença para o ticket médio (por cliente × por pedido), para o modelo não confundir as duas.
2. **Gráfico novo: top 5 cidades.** Barras horizontais no painel, que respeitam o filtro de categoria. No chat, a ferramenta aceita o parâmetro `n`.
3. **Intenção nova com parâmetro de datas: `resumo_periodo`.** Responde perguntas como "quanto vendemos no primeiro trimestre?" ou "e em julho?". O modelo converte o período em `data_inicio` e `data_fim`, e o Python faz o recorte incluindo o dia final.
4. **Portfólio:** este README, prints e testes automatizados.

Exemplo do que o Python devolve ao modelo para "Quanto vendemos no primeiro trimestre?":

```json
{"ferramenta": "resumo_periodo",
 "argumentos": {"data_inicio": "2025-01-01", "data_fim": "2025-03-31"},
 "resultado": {"receita": 66482.9, "pedidos": 200, "ticket_medio": 332.41}}
```

## Como instalar e rodar

Requisitos: Python 3.10 ou mais novo.

```bash
git clone https://github.com/alecvanende1109-art/data-pilot.git
cd data-pilot
python -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### Configurar o `.env`

1. Crie uma conta gratuita em [openrouter.ai](https://openrouter.ai) e gere uma chave em **Keys**.
2. Copie o arquivo de exemplo e cole a sua chave:

```bash
cp .env.example .env           # Windows: copy .env.example .env
```

```env
OPENROUTER_API_KEY=sk-or-...
OPENROUTER_MODEL=openrouter/free
```

O `.env` está no `.gitignore`, então a sua chave nunca vai para o GitHub. O painel funciona sem chave; só o chat precisa dela.

### Rodar o app

```bash
streamlit run app.py
```

Use `streamlit run`, e não `python app.py`. O app abre em http://localhost:8501.

O arquivo limpo já vem no repositório. Para refazer tudo a partir do dado cru:

```bash
python scripts/gerar_dados.py   # recria data/raw/sales.csv
python -m src.preparacao        # recria data/processed/sales_clean.csv
```

### Rodar os testes

```bash
python -m pytest
```

São 16 testes. Eles conferem as métricas com valores calculados à mão, a limpeza e a ida e volta do CSV com `;` e vírgula. Também conferem que **o número do chat é o mesmo do painel** e o laço de function calling, com um cliente falso, sem gastar chamadas da API.

## Observações

- O modelo gratuito `openrouter/free` tem limite de uso e varia de velocidade, então às vezes uma resposta falha. O app mostra o erro em vez de travar.
- Se trocar de modelo, confira no OpenRouter se ele suporta *tool calling*.

## Estrutura

```
data-pilot/
├── app.py                     # Streamlit: menus Painel e Conversa
├── src/
│   ├── preparacao.py          # limpeza do dado
│   ├── metricas.py            # uma função por pergunta de negócio
│   ├── ferramentas.py         # descrição e execução das ferramentas
│   └── agente.py              # laço de function calling com o OpenRouter
├── scripts/gerar_dados.py     # gera o sales.csv sintético
├── data/
│   ├── raw/sales.csv
│   └── processed/sales_clean.csv
├── tests/                     # pytest
├── docs/prints/               # capturas do painel
├── .env.example
└── requirements.txt
```
