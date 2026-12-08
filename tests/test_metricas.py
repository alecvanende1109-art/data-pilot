import pandas as pd
import pytest

from src import metricas
from src.preparacao import carregar_limpo, limpar, padronizar_status, salvar_limpo


@pytest.fixture
def df():
    return pd.DataFrame({
        "order_id": ["P1", "P2", "P3", "P4", "P5"],
        "order_date": pd.to_datetime(["2025-01-10", "2025-01-20", "2025-02-05", "2025-02-06", "2025-03-01"]),
        "customer_id": ["C1", "C1", "C2", "C3", "C2"],
        "city": ["São Paulo", "São Paulo", "Recife", "Curitiba", "Recife"],
        "category": ["Casa", "Moda", "Casa", "Casa", "Moda"],
        "quantity": [1, 2, 1, 1, 3],
        "unit_price": [100.0, 50.0, 200.0, 80.0, 10.0],
        "status": ["concluido", "concluido", "concluido", "cancelado", "concluido"],
        "revenue": [100.0, 100.0, 200.0, 80.0, 30.0],
    })


def test_metricas_basicas_usam_so_concluidos(df):
    assert metricas.receita_total(df) == 430.0
    assert metricas.total_pedidos(df) == 4
    assert metricas.ticket_medio(df) == 107.5
    assert metricas.clientes_unicos(df) == 2


def test_taxa_cancelamento_usa_todos_os_pedidos(df):
    assert metricas.taxa_cancelamento(df) == 20.0


def test_filtro_por_categoria(df):
    casa = metricas.filtrar(df, "Casa")
    assert metricas.receita_total(casa) == 300.0
    assert metricas.filtrar(df, "Todas").equals(df)


def test_receita_por_mes(df):
    mensal = metricas.receita_por_mes(df)
    assert mensal.to_dict(orient="records") == [
        {"mes": "2025-01", "receita": 200.0},
        {"mes": "2025-02", "receita": 200.0},
        {"mes": "2025-03", "receita": 30.0},
    ]


def test_receita_media_por_cliente(df):
    assert metricas.receita_media_por_cliente(df) == 215.0


def test_top_cidades(df):
    ranking = metricas.top_cidades(df, 2)
    assert ranking["cidade"].tolist() == ["Recife", "São Paulo"]
    assert ranking["receita"].tolist() == [230.0, 200.0]


def test_resumo_periodo_inclui_o_dia_final(df):
    resumo = metricas.resumo_periodo(df, "2025-01-01", "2025-02-05")
    assert resumo["receita"] == 400.0
    assert resumo["pedidos"] == 3


def test_resumo_periodo_rejeita_datas_invertidas(df):
    with pytest.raises(ValueError):
        metricas.resumo_periodo(df, "2025-03-01", "2025-01-01")


def test_limpeza():
    bruto = pd.DataFrame({
        "order_id": ["P1", "P1", "P2"],
        "order_date": ["2025-01-10 10:00", "2025-01-10 10:00", "05/02/2025 09:00"],
        "customer_id": ["C1", "C1", "C2"],
        "city": ["Recife"] * 3,
        "category": ["Casa"] * 3,
        "product": ["Luminária"] * 3,
        "quantity": [2, 2, 1],
        "unit_price": [10.5, 10.5, 20.0],
        "status": [" Concluído ", " Concluído ", "CANCELADO"],
    })
    limpo = limpar(bruto)
    assert len(limpo) == 2
    assert limpo["status"].tolist() == ["concluido", "cancelado"]
    assert limpo["order_date"].dt.month.tolist() == [1, 2]
    assert limpo["revenue"].tolist() == [21.0, 20.0]


def test_padronizar_status():
    assert padronizar_status(pd.Series(["CONCLUIDO", "concluído"])).tolist() == ["concluido", "concluido"]


def test_ida_e_volta_do_csv_limpo(df, tmp_path):
    arquivo = tmp_path / "limpo.csv"
    salvar_limpo(df, arquivo)
    assert ";" in arquivo.read_text().splitlines()[0]
    lido = carregar_limpo(arquivo)
    assert metricas.receita_total(lido) == metricas.receita_total(df)
