"""Traçados rodoviários entre pares de sedes, para a consulta livre da página.

Os caminhos vêm do Dijkstra do SciPy sobre a CSR da malha, no sentido mais barato
de cada par, e saem simplificados por Douglas-Peucker e quantizados para caber num
JSON servido ao navegador: o primeiro ponto é absoluto e os seguintes são diferenças.
"""

from __future__ import annotations

import numpy as np
from scipy.sparse.csgraph import dijkstra


def _douglas_peucker(pontos: np.ndarray, tolerancia: float) -> np.ndarray:
    """Índices dos vértices que fogem da corda mais que `tolerancia` graus.

    A corda é o segmento entre as pontas do trecho; o vértice mais distante dela é
    mantido e o trecho se parte em dois, até nenhum vértice passar da tolerância.
    """
    total = len(pontos)
    manter = np.zeros(total, dtype=bool)
    manter[0] = manter[-1] = True
    pilha = [(0, total - 1)]
    while pilha:
        inicio, fim = pilha.pop()
        if fim <= inicio + 1:
            continue
        a, b = pontos[inicio], pontos[fim]
        trecho = pontos[inicio + 1:fim]
        direcao = b - a
        norma = float(direcao @ direcao)
        if norma == 0:
            distancia = np.linalg.norm(trecho - a, axis=1)
        else:
            t = np.clip(((trecho - a) @ direcao) / norma, 0.0, 1.0)
            distancia = np.linalg.norm(trecho - (a + t[:, None] * direcao), axis=1)
        pico = int(np.argmax(distancia))
        if distancia[pico] > tolerancia:
            manter[inicio + 1 + pico] = True
            pilha.append((inicio, inicio + 1 + pico))
            pilha.append((inicio + 1 + pico, fim))
    return np.flatnonzero(manter)


def simplificar(pontos: np.ndarray, tolerancia: float = 0.002, teto: int = 24,
                previo: int = 120) -> np.ndarray:
    """Douglas-Peucker com dois limites: uma passada só e um teto de vértices.

    O caminho é decimado para `previo` pontos antes da passada, porque sobre milhares
    de nós o algoritmo fica quadrático. Se os vértices escolhidos ainda passarem de
    `teto`, ficam igualmente espaçados entre eles, o que preserva a preferência do
    Douglas-Peucker pelos trechos onde o traçado dobra.
    """
    if len(pontos) > previo:
        pontos = pontos[:: len(pontos) // previo]
    if len(pontos) <= 2:
        return pontos
    escolhidos = _douglas_peucker(pontos, tolerancia)
    if len(escolhidos) > teto:
        posicoes = np.linspace(0, len(escolhidos) - 1, teto).round().astype(int)
        escolhidos = escolhidos[posicoes]
    return pontos[escolhidos]


def polilinha(coords, caminho, escala: int = 1000, teto: int = 24,
              previo: int = 120) -> list[list[int]]:
    """Simplifica o caminho e devolve inteiros em unidades de 1/escala grau, em deltas."""
    pontos = np.round(np.asarray([coords[v] for v in caminho], dtype=float) * escala)
    pontos = simplificar(pontos.astype(float), teto=teto, previo=previo).astype(int)
    linha = [[int(pontos[0][0]), int(pontos[0][1])]]
    for anterior, atual in zip(pontos, pontos[1:]):
        linha.append([int(atual[0] - anterior[0]), int(atual[1] - anterior[1])])
    return linha


def tracados(A, alvo, coords, D_dir, teto: int = 24, previo: int = 120,
             escala: int = 1000) -> dict:
    """Um traçado por par de sedes, na ordem lexicográfica de (i, j) com i < j."""
    n = len(alvo)
    pares_por_origem: dict[int, list[int]] = {s: [] for s in range(n)}
    for s in range(n):
        for t in range(s + 1, n):
            origem, destino = (s, t) if D_dir[s, t] <= D_dir[t, s] else (t, s)
            pares_por_origem[origem].append(destino)

    linhas: dict[tuple[int, int], list[list[int]]] = {}
    for origem, destinos in pares_por_origem.items():
        if not destinos:
            continue
        _, pred = dijkstra(A, directed=True, indices=alvo[origem], return_predecessors=True)
        for destino in destinos:
            caminho = [alvo[destino]]
            while caminho[-1] != alvo[origem]:
                anterior = int(pred[caminho[-1]])
                if anterior < 0:  # inalcançável: não deve ocorrer na maior componente
                    raise ValueError(f"sem caminho de {origem} para {destino}")
                caminho.append(anterior)
            linhas[(min(origem, destino), max(origem, destino))] = polilinha(
                coords, caminho[::-1], escala=escala, teto=teto, previo=previo)

    return {
        "escala": escala,
        "n": n,
        "linhas": [linhas[(s, t)] for s in range(n) for t in range(s + 1, n)],
    }
