"""Data Pilot: painel de vendas que também conversa.

Rode com:
    streamlit run app.py
"""

import pandas as pd
import plotly.express as px
import streamlit as st

from src import metricas
from src.preparacao import ARQUIVO_LIMPO, carregar_limpo, preparar

st.set_page_config(page_title="Data Pilot", page_icon="📊", layout="wide")

MESES = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]


def reais(valor: float) -> str:
    return f"R$ {valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


@st.cache_data
def carregar_dados() -> pd.DataFrame:
    if not ARQUIVO_LIMPO.exists():
        preparar()
    return carregar_limpo()


def tela_painel(df: pd.DataFrame) -> None:
    st.title("📊 Painel de vendas")
    categorias = ["Todas"] + sorted(df["category"].unique())
    categoria = st.selectbox("Categoria", categorias)
    dados = metricas.filtrar(df, categoria)

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Receita total", reais(metricas.receita_total(dados)))
    c2.metric("Pedidos", f"{metricas.total_pedidos(dados):,}".replace(",", "."))
    c3.metric("Ticket médio", reais(metricas.ticket_medio(dados)))
    c4.metric("Receita média por cliente", reais(metricas.receita_media_por_cliente(dados)))

    c5, c6, _, _ = st.columns(4)
    c5.metric("Clientes únicos", metricas.clientes_unicos(dados))
    c6.metric("Taxa de cancelamento", f"{metricas.taxa_cancelamento(dados):.2f}%".replace(".", ","))

    esquerda, direita = st.columns([3, 2])
    with esquerda:
        mensal = metricas.receita_por_mes(dados)
        mensal["mes"] = mensal["mes"].map(lambda m: f"{MESES[int(m[5:]) - 1]}/{m[2:4]}")
        grafico = px.bar(mensal, x="mes", y="receita", title="Receita por mês", labels={"mes": "Mês", "receita": "Receita (R$)"})
        grafico.update_xaxes(type="category")
        st.plotly_chart(grafico, use_container_width=True)
    with direita:
        cidades = metricas.top_cidades(dados, 5).sort_values("receita")
        grafico = px.bar(cidades, x="receita", y="cidade", orientation="h", title="Top 5 cidades por receita",
                         labels={"cidade": "", "receita": "Receita (R$)"})
        st.plotly_chart(grafico, use_container_width=True)

    st.caption("Métricas calculadas sobre pedidos concluídos. A taxa de cancelamento considera todos os pedidos.")


def tela_conversa(df: pd.DataFrame) -> None:
    from src.agente import perguntar  # só carrega o cliente da API quando o chat é aberto

    st.title("💬 Converse com os dados")
    st.caption("O Python calcula, a IA só explica. Exemplos: \"Qual foi a receita total?\", "
               "\"Quais as 3 cidades que mais vendem em Eletrônicos?\", \"Quanto vendemos no primeiro trimestre?\"")

    if "mensagens" not in st.session_state:
        st.session_state.mensagens = []

    for msg in st.session_state.mensagens:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            for uso in msg.get("ferramentas", []):
                st.caption(f"🔧 {uso['nome']}({uso['argumentos'] or ''})")

    pergunta = st.chat_input("Pergunte sobre as vendas")
    if not pergunta:
        return

    with st.chat_message("user"):
        st.markdown(pergunta)

    historico = [{"role": m["role"], "content": m["content"]} for m in st.session_state.mensagens]
    with st.chat_message("assistant"):
        with st.spinner("Consultando os dados..."):
            try:
                resposta = perguntar(df, pergunta, historico)
                texto, usadas = resposta.texto, resposta.ferramentas_usadas
            except Exception as erro:  # modelo gratuito pode falhar ou atingir o limite de uso
                texto, usadas = f"Não consegui falar com o modelo agora: {erro}", []
        st.markdown(texto)
        for uso in usadas:
            st.caption(f"🔧 {uso['nome']}({uso['argumentos'] or ''})")

    st.session_state.mensagens.append({"role": "user", "content": pergunta})
    st.session_state.mensagens.append({"role": "assistant", "content": texto, "ferramentas": usadas})


df = carregar_dados()
menu = st.sidebar.radio("Data Pilot", ["Painel", "Conversa"])
if menu == "Painel":
    tela_painel(df)
else:
    tela_conversa(df)
