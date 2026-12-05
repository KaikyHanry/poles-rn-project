"""Carrega os 167 municípios do RN: sede, centroide e região imediata do IBGE."""

from __future__ import annotations

import csv
import json
import unicodedata
import urllib.request
from pathlib import Path

import numpy as np

from src.algoritmos import haversine

RAIZ = Path(__file__).resolve().parent.parent
DADOS_IBGE = RAIZ / "doc" / "dados"
SEDES_CSV = RAIZ / "data" / "sedes_rn.csv"

IBGE_MALHAS = ("https://servicodados.ibge.gov.br/api/v3/malhas/estados/24"
               "?formato=application/vnd.geo+json&qualidade=intermediaria&intrarregiao=municipio")
IBGE_LOCALIDADES = "https://servicodados.ibge.gov.br/api/v1/localidades/estados/RN/municipios"


def garantir_dados() -> None:
    """Baixa os dois JSON do IBGE se ainda não estiverem no cache de doc/dados/."""
    DADOS_IBGE.mkdir(parents=True, exist_ok=True)
    for nome, url in (("rn_malhas_municipios.json", IBGE_MALHAS),
                      ("rn_municipios_ibge.json", IBGE_LOCALIDADES)):
        destino = DADOS_IBGE / nome
        if not destino.exists():
            print(f"baixando {nome}", flush=True)
            urllib.request.urlretrieve(url, destino)


def _centroide(geometria: dict) -> tuple[float, float]:
    """Centroide do maior anel do polígono (mesma conta de doc/gerar_figura.py)."""
    aneis = (geometria["coordinates"] if geometria["type"] == "Polygon"
             else [r for p in geometria["coordinates"] for r in p])
    anel = max(aneis, key=len)
    a = cx = cy = 0.0
    for (x1, y1), (x2, y2) in zip(anel, anel[1:] + anel[:1]):
        f = x1 * y2 - x2 * y1
        a += f
        cx += (x1 + x2) * f
        cy += (y1 + y2) * f
    return cx / (3 * a), cy / (3 * a)


def carregar() -> list[dict]:
    """Um dicionário por município, na ordem da malha do IBGE.

    Chaves: codigo, nome, sede (lon, lat), centroide (lon, lat), regiao_id, regiao_nome.
    """
    malha = json.loads((DADOS_IBGE / "rn_malhas_municipios.json").read_text(encoding="utf-8"))
    locais = json.loads((DADOS_IBGE / "rn_municipios_ibge.json").read_text(encoding="utf-8"))
    por_codigo = {str(m["id"]): m for m in locais}
    with SEDES_CSV.open(encoding="utf-8") as f:
        sedes = {r["codigo_ibge"]: (float(r["longitude"]), float(r["latitude"]))
                 for r in csv.DictReader(f)}

    municipios = []
    for feature in malha["features"]:
        codigo = feature["properties"]["codarea"]
        info = por_codigo[codigo]
        municipios.append({
            "codigo": codigo,
            "nome": info["nome"],
            "sede": sedes[codigo],
            "centroide": _centroide(feature["geometry"]),
            "regiao_id": info["regiao-imediata"]["id"],
            "regiao_nome": info["regiao-imediata"]["nome"],
        })
    return municipios


def matriz_geodesica(pontos) -> np.ndarray:
    """Matriz simétrica de distâncias em linha reta (km) entre pontos (lon, lat)."""
    n = len(pontos)
    D = np.zeros((n, n))
    for i in range(n):
        for j in range(i + 1, n):
            D[i, j] = D[j, i] = haversine(pontos[i], pontos[j])
    return D


def _sem_acento(texto: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", texto)
                   if unicodedata.category(c) != "Mn").lower()


def polos_ibge(municipios: list[dict]) -> dict[int, int]:
    """regiao_id -> índice do município que dá nome à região imediata."""
    indice = {_sem_acento(m["nome"]): i for i, m in enumerate(municipios)}
    if "assu" in indice:
        indice["acu"] = indice["assu"]
    elif "acu" in indice:
        indice["assu"] = indice["acu"]
    polos: dict[int, int] = {}
    for m in municipios:
        for parte in m["regiao_nome"].split(" - "):
            if _sem_acento(parte) in indice:
                polos[m["regiao_id"]] = indice[_sem_acento(parte)]
                break
    return polos
