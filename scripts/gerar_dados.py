"""Gera a planilha de vendas bruta (data/raw/sales.csv).

Os dados são sintéticos, mas imitam os problemas de uma exportação real:
datas como texto, status escrito de jeitos diferentes e linhas duplicadas.
A semente fixa garante que o arquivo seja sempre o mesmo.

Uso:
    python scripts/gerar_dados.py
"""

from pathlib import Path
import random

import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
DESTINO = RAIZ / "data" / "raw" / "sales.csv"

CATALOGO = {
    "Eletrônicos": [("Fone Bluetooth", 189.90), ("Smartwatch", 549.00), ("Caixa de Som", 329.90), ("Carregador Turbo", 89.90)],
    "Casa": [("Cafeteira", 279.00), ("Jogo de Panelas", 399.90), ("Luminária", 129.90), ("Aspirador", 459.00)],
    "Moda": [("Camiseta", 59.90), ("Tênis Casual", 299.90), ("Mochila", 179.90), ("Jaqueta", 249.90)],
    "Livros": [("Romance", 49.90), ("Livro Técnico", 119.90), ("HQ", 39.90), ("Box Coleção", 189.90)],
    "Esportes": [("Garrafa Térmica", 79.90), ("Tapete de Yoga", 99.90), ("Halteres 5kg", 149.90), ("Bola de Futebol", 119.90)],
}

CIDADES = [
    ("São Paulo", 30), ("Rio de Janeiro", 16), ("Belo Horizonte", 10), ("Curitiba", 9),
    ("Porto Alegre", 8), ("Salvador", 7), ("Recife", 6), ("Fortaleza", 5),
    ("Brasília", 5), ("Campinas", 4),
]

# O mesmo status escrito de vários jeitos, como acontece em planilhas reais.
STATUS = [
    ("concluido", 40), ("Concluído", 18), ("CONCLUIDO", 10), (" concluído ", 7),
    ("cancelado", 8), ("Cancelado", 5), ("CANCELADO", 2),
    ("pendente", 6), ("Pendente", 4),
]


def _sorteio(opcoes, rng):
    itens, pesos = zip(*opcoes)
    return rng.choices(itens, weights=pesos, k=1)[0]


def gerar(n_pedidos: int = 1200, semente: int = 42) -> pd.DataFrame:
    rng = random.Random(semente)
    clientes = [f"C{num:04d}" for num in range(1, 381)]
    inicio = pd.Timestamp("2025-01-01")

    linhas = []
    for numero in range(1, n_pedidos + 1):
        categoria = rng.choice(list(CATALOGO))
        produto, preco = rng.choice(CATALOGO[categoria])
        data = inicio + pd.Timedelta(days=rng.randint(0, 364), hours=rng.randint(8, 22))
        # Metade das datas vem em ISO, metade no formato brasileiro.
        data_txt = data.strftime("%Y-%m-%d %H:%M") if rng.random() < 0.5 else data.strftime("%d/%m/%Y %H:%M")
        linhas.append({
            "order_id": f"P{numero:05d}",
            "order_date": data_txt,
            "customer_id": rng.choice(clientes),
            "city": _sorteio(CIDADES, rng),
            "category": categoria,
            "product": produto,
            "quantity": rng.choices([1, 2, 3, 4], weights=[60, 25, 10, 5])[0],
            "unit_price": preco,
            "status": _sorteio(STATUS, rng),
        })

    df = pd.DataFrame(linhas)
    # Cerca de 3% de linhas duplicadas, como numa exportação feita duas vezes.
    duplicadas = df.sample(frac=0.03, random_state=semente)
    return pd.concat([df, duplicadas]).sample(frac=1, random_state=semente).reset_index(drop=True)


if __name__ == "__main__":
    DESTINO.parent.mkdir(parents=True, exist_ok=True)
    dados = gerar()
    dados.to_csv(DESTINO, index=False)
    print(f"{len(dados)} linhas salvas em {DESTINO.relative_to(RAIZ)}")
