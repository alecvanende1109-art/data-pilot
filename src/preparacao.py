"""Etapa 1: preparar o dado.

Lê o sales.csv bruto, converte datas, padroniza o status, remove duplicados
e cria a coluna de receita. O arquivo limpo usa ';' como separador e vírgula
como decimal, e é lido de volta exatamente do mesmo jeito.
"""

from pathlib import Path
import unicodedata

import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
ARQUIVO_BRUTO = RAIZ / "data" / "raw" / "sales.csv"
ARQUIVO_LIMPO = RAIZ / "data" / "processed" / "sales_clean.csv"

SEPARADOR = ";"
DECIMAL = ","


def _sem_acento(texto: str) -> str:
    normal = unicodedata.normalize("NFKD", texto)
    return "".join(c for c in normal if not unicodedata.combining(c))


def padronizar_status(status: pd.Series) -> pd.Series:
    """' Concluído ', 'CONCLUIDO' e 'concluido' viram todos 'concluido'."""
    return status.astype(str).str.strip().str.lower().map(_sem_acento)


def converter_datas(datas: pd.Series) -> pd.Series:
    """Aceita '2025-03-10 14:00' e '10/03/2025 14:00' na mesma coluna."""
    iso = pd.to_datetime(datas, format="%Y-%m-%d %H:%M", errors="coerce")
    brasileiro = pd.to_datetime(datas, format="%d/%m/%Y %H:%M", errors="coerce")
    return iso.fillna(brasileiro)


def limpar(bruto: pd.DataFrame) -> pd.DataFrame:
    df = bruto.drop_duplicates().copy()
    df["order_date"] = converter_datas(df["order_date"])
    df["status"] = padronizar_status(df["status"])
    df = df.dropna(subset=["order_date"])
    df["revenue"] = (df["quantity"] * df["unit_price"]).round(2)
    return df.sort_values("order_date").reset_index(drop=True)


def salvar_limpo(df: pd.DataFrame, destino: Path = ARQUIVO_LIMPO) -> None:
    destino.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(destino, index=False, sep=SEPARADOR, decimal=DECIMAL)


def carregar_limpo(origem: Path = ARQUIVO_LIMPO) -> pd.DataFrame:
    """Lê com o mesmo separador e decimal usados na gravação."""
    return pd.read_csv(origem, sep=SEPARADOR, decimal=DECIMAL, parse_dates=["order_date"])


def preparar(origem: Path = ARQUIVO_BRUTO, destino: Path = ARQUIVO_LIMPO) -> pd.DataFrame:
    df = limpar(pd.read_csv(origem))
    salvar_limpo(df, destino)
    return df


if __name__ == "__main__":
    bruto = pd.read_csv(ARQUIVO_BRUTO)
    limpo = preparar()
    print(f"Bruto: {len(bruto)} linhas | Limpo: {len(limpo)} linhas")
    print("Status:", limpo["status"].value_counts().to_dict())
    print(f"Arquivo salvo em {ARQUIVO_LIMPO.relative_to(RAIZ)}")
