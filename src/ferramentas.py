"""Etapa 5: as ferramentas que o modelo pode chamar.

Cada ferramenta tem nome, descrição e parâmetros no formato de function
calling da API do OpenAI (que o OpenRouter segue). O modelo só escolhe a
ferramenta; quem calcula é sempre o Python, pela função em metricas.py.
"""

from __future__ import annotations

import json
from typing import Any, Callable

import pandas as pd

from src import metricas

CATEGORIAS = ["Eletrônicos", "Casa", "Moda", "Livros", "Esportes"]

_PARAM_CATEGORIA = {
    "type": "string",
    "enum": CATEGORIAS,
    "description": "Categoria de produto para filtrar. Omita para considerar todas as categorias.",
}


def _ferramenta(nome: str, descricao: str, propriedades: dict | None = None, obrigatorios: list | None = None) -> dict:
    return {
        "type": "function",
        "function": {
            "name": nome,
            "description": descricao,
            "parameters": {
                "type": "object",
                "properties": propriedades or {},
                "required": obrigatorios or [],
            },
        },
    }


FERRAMENTAS: list[dict] = [
    _ferramenta(
        "receita_total",
        "Receita total (faturamento) em reais dos pedidos concluídos. Use para perguntas sobre quanto a loja vendeu ou faturou no total.",
        {"categoria": _PARAM_CATEGORIA},
    ),
    _ferramenta(
        "total_pedidos",
        "Quantidade de pedidos concluídos. Use para perguntas sobre quantos pedidos ou vendas foram feitos.",
        {"categoria": _PARAM_CATEGORIA},
    ),
    _ferramenta(
        "ticket_medio",
        "Ticket médio em reais: receita dividida pelo número de pedidos concluídos. Use para perguntas sobre o valor médio de um pedido.",
        {"categoria": _PARAM_CATEGORIA},
    ),
    _ferramenta(
        "clientes_unicos",
        "Número de clientes diferentes que tiveram ao menos um pedido concluído.",
        {"categoria": _PARAM_CATEGORIA},
    ),
    _ferramenta(
        "taxa_cancelamento",
        "Percentual (0 a 100) de pedidos cancelados sobre todos os pedidos. Use para perguntas sobre cancelamentos.",
        {"categoria": _PARAM_CATEGORIA},
    ),
    _ferramenta(
        "receita_por_mes",
        "Receita de cada mês do ano, em reais. Use para perguntas sobre evolução mensal, melhor ou pior mês.",
        {"categoria": _PARAM_CATEGORIA},
    ),
    _ferramenta(
        "receita_media_por_cliente",
        "Receita média por cliente em reais: quanto cada cliente gastou, em média, somando todos os seus pedidos concluídos. "
        "Diferente do ticket médio, que é por pedido.",
        {"categoria": _PARAM_CATEGORIA},
    ),
    _ferramenta(
        "top_cidades",
        "Ranking das cidades que mais faturaram (receita de pedidos concluídos).",
        {
            "n": {"type": "integer", "minimum": 1, "maximum": 10, "description": "Quantas cidades listar. Padrão: 5."},
            "categoria": _PARAM_CATEGORIA,
        },
    ),
    _ferramenta(
        "resumo_periodo",
        "Receita, pedidos e ticket médio entre duas datas. Use quando a pergunta citar um mês, trimestre, semestre ou intervalo de datas. "
        "Os dados cobrem o ano de 2025.",
        {
            "data_inicio": {"type": "string", "description": "Data inicial no formato AAAA-MM-DD, inclusive."},
            "data_fim": {"type": "string", "description": "Data final no formato AAAA-MM-DD, inclusive."},
            "categoria": _PARAM_CATEGORIA,
        },
        ["data_inicio", "data_fim"],
    ),
]


def _com_categoria(funcao: Callable) -> Callable:
    def executar(df: pd.DataFrame, categoria: str | None = None, **kwargs: Any):
        return funcao(metricas.filtrar(df, categoria), **kwargs)
    return executar


def _tabela(funcao: Callable) -> Callable:
    """Converte DataFrames em listas de dicionários, que viram JSON."""
    def executar(df: pd.DataFrame, **kwargs: Any):
        return funcao(df, **kwargs).to_dict(orient="records")
    return executar


EXECUTORES: dict[str, Callable] = {
    "receita_total": _com_categoria(metricas.receita_total),
    "total_pedidos": _com_categoria(metricas.total_pedidos),
    "ticket_medio": _com_categoria(metricas.ticket_medio),
    "clientes_unicos": _com_categoria(metricas.clientes_unicos),
    "taxa_cancelamento": _com_categoria(metricas.taxa_cancelamento),
    "receita_por_mes": _com_categoria(_tabela(metricas.receita_por_mes)),
    "receita_media_por_cliente": _com_categoria(metricas.receita_media_por_cliente),
    "top_cidades": _com_categoria(_tabela(metricas.top_cidades)),
    "resumo_periodo": _com_categoria(metricas.resumo_periodo),
}


def executar_ferramenta(df: pd.DataFrame, nome: str, argumentos: str | dict | None) -> str:
    """Executa a ferramenta pedida pelo modelo e devolve o resultado em JSON.

    Erros também voltam como JSON, para o modelo poder explicar o problema
    em vez de inventar um número.
    """
    if nome not in EXECUTORES:
        return json.dumps({"erro": f"Ferramenta desconhecida: {nome}"}, ensure_ascii=False)
    try:
        args = json.loads(argumentos) if isinstance(argumentos, str) and argumentos.strip() else (argumentos or {})
        resultado = EXECUTORES[nome](df, **args)
    except (TypeError, ValueError) as erro:
        return json.dumps({"erro": str(erro)}, ensure_ascii=False)
    return json.dumps({"ferramenta": nome, "argumentos": args, "resultado": resultado}, ensure_ascii=False, default=str)
