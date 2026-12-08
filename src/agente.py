"""Etapa 4 e 5: o chat com o modelo de linguagem, pelo OpenRouter.

Sem framework de agentes: um laço simples de function calling.
1. Envia a pergunta e a lista de ferramentas.
2. Se o modelo pedir uma ferramenta, o Python executa e devolve o resultado.
3. Repete até o modelo responder em texto.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field

import pandas as pd
from dotenv import load_dotenv
from openai import OpenAI

from src.ferramentas import FERRAMENTAS, executar_ferramenta

load_dotenv()

URL_OPENROUTER = "https://openrouter.ai/api/v1"
MODELO_PADRAO = "openrouter/free"
MAX_RODADAS = 5

PROMPT_SISTEMA = """Você é o Data Pilot, assistente de análise de vendas de uma loja online.
Regras:
- Todo número da resposta deve vir de uma ferramenta. Nunca calcule nem invente valores.
- Se nenhuma ferramenta responder à pergunta, diga isso com clareza.
- Responda em português do Brasil, de forma curta, com valores em reais no formato R$ 1.234,56.
- Os dados cobrem pedidos de janeiro a dezembro de 2025.
"""


@dataclass
class Resposta:
    texto: str
    ferramentas_usadas: list[dict] = field(default_factory=list)


def criar_cliente() -> OpenAI:
    chave = os.getenv("OPENROUTER_API_KEY")
    if not chave:
        raise RuntimeError("Defina OPENROUTER_API_KEY no arquivo .env (veja o .env.example).")
    return OpenAI(base_url=URL_OPENROUTER, api_key=chave)


def perguntar(
    df: pd.DataFrame,
    pergunta: str,
    historico: list[dict] | None = None,
    cliente: OpenAI | None = None,
    modelo: str | None = None,
) -> Resposta:
    cliente = cliente or criar_cliente()
    modelo = modelo or os.getenv("OPENROUTER_MODEL", MODELO_PADRAO)

    mensagens = [{"role": "system", "content": PROMPT_SISTEMA}]
    mensagens += historico or []
    mensagens.append({"role": "user", "content": pergunta})

    usadas: list[dict] = []
    for _ in range(MAX_RODADAS):
        resposta = cliente.chat.completions.create(model=modelo, messages=mensagens, tools=FERRAMENTAS)
        mensagem = resposta.choices[0].message

        if not mensagem.tool_calls:
            return Resposta(texto=mensagem.content or "", ferramentas_usadas=usadas)

        mensagens.append({
            "role": "assistant",
            "content": mensagem.content or "",
            "tool_calls": [
                {"id": c.id, "type": "function", "function": {"name": c.function.name, "arguments": c.function.arguments}}
                for c in mensagem.tool_calls
            ],
        })
        for chamada in mensagem.tool_calls:
            resultado = executar_ferramenta(df, chamada.function.name, chamada.function.arguments)
            usadas.append({"nome": chamada.function.name, "argumentos": chamada.function.arguments, "resultado": json.loads(resultado)})
            mensagens.append({"role": "tool", "tool_call_id": chamada.id, "content": resultado})

    return Resposta(texto="Não consegui concluir a resposta. Tente reformular a pergunta.", ferramentas_usadas=usadas)
