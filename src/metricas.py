"""Etapa 2: calcular as métricas.

Uma função por pergunta de negócio. Todas trabalham sobre pedidos concluídos,
exceto a taxa de cancelamento, que precisa de todos os pedidos.
O painel e o chat usam exatamente estas funções, então os números batem.
"""

from __future__ import annotations

import pandas as pd

CONCLUIDO = "concluido"
CANCELADO = "cancelado"


def filtrar(df: pd.DataFrame, categoria: str | None = None) -> pd.DataFrame:
    """Filtra por categoria. None ou 'Todas' devolve tudo."""
    if not categoria or categoria == "Todas":
        return df
    return df[df["category"] == categoria]


def concluidos(df: pd.DataFrame) -> pd.DataFrame:
    return df[df["status"] == CONCLUIDO]


def receita_total(df: pd.DataFrame) -> float:
    return round(float(concluidos(df)["revenue"].sum()), 2)


def total_pedidos(df: pd.DataFrame) -> int:
    return int(concluidos(df)["order_id"].nunique())


def ticket_medio(df: pd.DataFrame) -> float:
    pedidos = total_pedidos(df)
    return round(receita_total(df) / pedidos, 2) if pedidos else 0.0


def clientes_unicos(df: pd.DataFrame) -> int:
    return int(concluidos(df)["customer_id"].nunique())


def taxa_cancelamento(df: pd.DataFrame) -> float:
    """Percentual de pedidos cancelados sobre todos os pedidos (0 a 100)."""
    total = df["order_id"].nunique()
    if not total:
        return 0.0
    cancelados = df.loc[df["status"] == CANCELADO, "order_id"].nunique()
    return round(100 * cancelados / total, 2)


def receita_por_mes(df: pd.DataFrame) -> pd.DataFrame:
    base = concluidos(df)
    mensal = (
        base.groupby(base["order_date"].dt.to_period("M"))["revenue"]
        .sum()
        .round(2)
        .reset_index()
    )
    mensal.columns = ["mes", "receita"]
    mensal["mes"] = mensal["mes"].astype(str)
    return mensal


# ---- Melhorias escolhidas -------------------------------------------------

def receita_media_por_cliente(df: pd.DataFrame) -> float:
    """Métrica nova: quanto cada cliente gastou, em média, no período."""
    clientes = clientes_unicos(df)
    return round(receita_total(df) / clientes, 2) if clientes else 0.0


def top_cidades(df: pd.DataFrame, n: int = 5) -> pd.DataFrame:
    """Gráfico novo: as n cidades com maior receita."""
    ranking = (
        concluidos(df)
        .groupby("city")["revenue"]
        .sum()
        .round(2)
        .sort_values(ascending=False)
        .head(n)
        .reset_index()
    )
    ranking.columns = ["cidade", "receita"]
    return ranking


def resumo_periodo(df: pd.DataFrame, data_inicio: str, data_fim: str) -> dict:
    """Intenção nova: receita, pedidos e ticket médio entre duas datas (inclusive)."""
    inicio = pd.Timestamp(data_inicio)
    fim = pd.Timestamp(data_fim) + pd.Timedelta(days=1)  # inclui o dia final inteiro
    if fim <= inicio:
        raise ValueError("A data final precisa ser igual ou posterior à inicial.")
    recorte = df[(df["order_date"] >= inicio) & (df["order_date"] < fim)]
    return {
        "data_inicio": inicio.date().isoformat(),
        "data_fim": (fim - pd.Timedelta(days=1)).date().isoformat(),
        "receita": receita_total(recorte),
        "pedidos": total_pedidos(recorte),
        "ticket_medio": ticket_medio(recorte),
    }
