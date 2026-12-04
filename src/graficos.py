"""Desenho dos mapas dos notebooks (matplotlib)."""

from __future__ import annotations

import json

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.collections import LineCollection

from src.municipios import DADOS_IBGE

AZUL, LARANJA, VERDE = "#257de0", "#f47230", "#00b894"
CINZA, CINZA_CLARO, TINTA = "#666666", "#dddddd", "#191919"


def mapa_rn(ax=None, titulo: str = "", tamanho=(10, 6)):
    """Eixo com os contornos municipais ao fundo."""
    if ax is None:
        _, ax = plt.subplots(figsize=tamanho)
    malha = json.loads((DADOS_IBGE / "rn_malhas_municipios.json").read_text(encoding="utf-8"))
    contornos = []
    for f in malha["features"]:
        g = f["geometry"]
        poligonos = [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]
        contornos += [np.array(p[0]) for p in poligonos]
    ax.add_collection(LineCollection(contornos, colors=CINZA_CLARO, linewidths=0.5, zorder=0))
    ax.autoscale_view()
    ax.set_aspect(1 / np.cos(np.radians(-5.8)))
    ax.set_axis_off()
    ax.set_title(titulo, color=TINTA, loc="left")
    return ax


def desenhar_arestas(ax, pontos, arestas, cor=AZUL, largura=1.2, rotulo=None):
    """arestas: lista de pares (u, v) de índices em `pontos`."""
    segmentos = [(pontos[u], pontos[v]) for u, v in arestas]
    ax.add_collection(LineCollection(segmentos, colors=cor, linewidths=largura, label=rotulo))


def desenhar_pontos(ax, pontos, cor=CINZA, tamanho=8, **kw):
    xy = np.array(pontos)
    ax.scatter(xy[:, 0], xy[:, 1], s=tamanho, color=cor, zorder=3, **kw)


def estilo_eixos(ax):
    """Grade discreta e sem moldura superior/direita, para os gráficos que não são mapas."""
    ax.grid(color="#eeeeee", linewidth=0.8)
    ax.set_axisbelow(True)
    for lado in ("top", "right"):
        ax.spines[lado].set_visible(False)
