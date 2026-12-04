"""Escolha de polos regionais e custo da rede em dois níveis.

Custo = soma das ligações município -> polo + árvore geradora mínima entre os polos.
Todas as funções recebem uma matriz de distâncias D (geodésica ou rodoviária).
"""

from __future__ import annotations

import numpy as np

from src.algoritmos import arestas_do_grafo_completo, kruskal


def custo_da_rede(D: np.ndarray, polos: list[int], atribuicao: list[int] | None = None) -> dict:
    """Sem `atribuicao`, cada município se liga ao polo mais próximo."""
    n = len(D)
    if atribuicao is None:
        atribuicao = [polos[int(np.argmin(D[i, polos]))] for i in range(n)]
    ligacoes = np.array([D[i, atribuicao[i]] for i in range(n)])
    arvore, _ = kruskal(len(polos), arestas_do_grafo_completo(D[np.ix_(polos, polos)]))
    espinha = [(polos[u], polos[v]) for _, u, v in arvore]
    return {
        "total": float(ligacoes.sum() + sum(w for w, _, _ in arvore)),
        "estrelas": float(ligacoes.sum()),
        "espinha": float(sum(w for w, _, _ in arvore)),
        "raio": float(ligacoes.max()),
        "polos": list(polos),
        "atribuicao": list(atribuicao),
        "arestas_espinha": espinha,
    }


def k_centro(D: np.ndarray, k: int, inicio: int) -> list[int]:
    """Guloso do ponto mais distante (Gonzalez). O resultado depende de `inicio`."""
    polos = [inicio]
    while len(polos) < k:
        polos.append(int(D[:, polos].min(axis=1).argmax()))
    return polos


def k_mediana(D: np.ndarray, k: int) -> list[int]:
    """Guloso: a cada passo, entra o polo que mais reduz a soma das distâncias."""
    polos: list[int] = []
    atual = np.full(len(D), np.inf)
    while len(polos) < k:
        somas = np.minimum(atual[:, None], D).sum(axis=0)
        somas[polos] = np.inf
        j = int(somas.argmin())
        polos.append(j)
        atual = np.minimum(atual, D[:, j])
    return polos
