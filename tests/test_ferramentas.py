"""Testa as ferramentas e o laço de function calling sem chamar a API real."""

import json
from types import SimpleNamespace

import pytest

from src import metricas
from src.agente import perguntar
from src.ferramentas import EXECUTORES, FERRAMENTAS, executar_ferramenta
from src.preparacao import carregar_limpo


@pytest.fixture(scope="module")
def df():
    return carregar_limpo()


def test_toda_ferramenta_descrita_tem_executor():
    nomes = {f["function"]["name"] for f in FERRAMENTAS}
    assert nomes == set(EXECUTORES)


def test_chat_e_painel_usam_o_mesmo_numero(df):
    resposta = json.loads(executar_ferramenta(df, "receita_total", "{}"))
    assert resposta["resultado"] == metricas.receita_total(df)

    resposta = json.loads(executar_ferramenta(df, "ticket_medio", '{"categoria": "Moda"}'))
    assert resposta["resultado"] == metricas.ticket_medio(metricas.filtrar(df, "Moda"))


def test_ferramenta_com_parametros(df):
    resposta = json.loads(executar_ferramenta(df, "top_cidades", {"n": 3}))
    assert len(resposta["resultado"]) == 3

    resposta = json.loads(executar_ferramenta(df, "resumo_periodo", '{"data_inicio": "2025-01-01", "data_fim": "2025-03-31"}'))
    assert resposta["resultado"]["receita"] > 0


def test_erros_voltam_como_json(df):
    assert "erro" in json.loads(executar_ferramenta(df, "nao_existe", "{}"))
    assert "erro" in json.loads(executar_ferramenta(df, "resumo_periodo", '{"data_inicio": "2025-05-01", "data_fim": "2025-01-01"}'))


class ClienteFalso:
    """Imita o cliente do OpenAI: primeiro pede uma ferramenta, depois responde em texto."""

    def __init__(self):
        self.chamadas = []
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._create))

    def _create(self, **kwargs):
        self.chamadas.append(kwargs)
        if len(self.chamadas) == 1:
            chamada = SimpleNamespace(id="call_1", function=SimpleNamespace(name="receita_total", arguments="{}"))
            mensagem = SimpleNamespace(content=None, tool_calls=[chamada])
        else:
            resultado = json.loads(kwargs["messages"][-1]["content"])["resultado"]
            mensagem = SimpleNamespace(content=f"A receita total foi {resultado}.", tool_calls=None)
        return SimpleNamespace(choices=[SimpleNamespace(message=mensagem)])


def test_laco_de_function_calling(df):
    cliente = ClienteFalso()
    resposta = perguntar(df, "Qual a receita total?", cliente=cliente, modelo="teste")
    assert str(metricas.receita_total(df)) in resposta.texto
    assert resposta.ferramentas_usadas[0]["nome"] == "receita_total"
    assert cliente.chamadas[0]["tools"] == FERRAMENTAS
    assert cliente.chamadas[1]["messages"][-1]["role"] == "tool"
