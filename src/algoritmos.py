"""Algoritmos de grafos da unidade, implementados do zero.

Kruskal (com união-busca), Prim, Dijkstra, A* e Dijkstra de múltiplas origens.
Os testes em tests/test_algoritmos.py conferem cada um contra o NetworkX.

Representações usadas:
- lista de arestas: [(peso, u, v), ...] com u e v inteiros de 0 a n-1;
- lista de adjacência: adj[u] = [(v, peso), ...] (dirigida);
- matriz de distâncias: D[i][j], para o grafo completo entre as sedes.
"""

from __future__ import annotations

import heapq
import math

RAIO_TERRA_KM = 6371.0088


def haversine(a: tuple[float, float], b: tuple[float, float]) -> float:
    """Distância em km, pela superfície da Terra, entre dois pontos (lon, lat) em graus."""
    lon1, lat1, lon2, lat2 = map(math.radians, (*a, *b))
    h = (math.sin((lat2 - lat1) / 2) ** 2
         + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2)
    return 2 * RAIO_TERRA_KM * math.asin(math.sqrt(h))


# ---------------------------------------------------------------- árvore geradora mínima

class UniaoBusca:
    """Conjuntos disjuntos com união por tamanho e compressão de caminho."""

    def __init__(self, n: int):
        self.pai = list(range(n))
        self.tamanho = [1] * n

    def raiz(self, x: int) -> int:
        while self.pai[x] != x:
            self.pai[x] = self.pai[self.pai[x]]  # encurta o caminho
            x = self.pai[x]
        return x

    def unir(self, a: int, b: int) -> bool:
        """Une os conjuntos de a e b. Devolve False se já eram o mesmo (a aresta fecharia ciclo)."""
        ra, rb = self.raiz(a), self.raiz(b)
        if ra == rb:
            return False
        if self.tamanho[ra] < self.tamanho[rb]:
            ra, rb = rb, ra
        self.pai[rb] = ra
        self.tamanho[ra] += self.tamanho[rb]
        return True


def arestas_do_grafo_completo(D) -> list[tuple[float, int, int]]:
    """As n(n-1)/2 arestas de uma matriz simétrica de distâncias."""
    n = len(D)
    return [(float(D[i][j]), i, j) for i in range(n) for j in range(i + 1, n)]


def kruskal(n: int, arestas) -> tuple[list[tuple[float, int, int]], int]:
    """Devolve (arestas aceitas, quantidade de arestas examinadas até fechar a árvore)."""
    conjuntos = UniaoBusca(n)
    aceitas: list[tuple[float, int, int]] = []
    examinadas = 0
    for peso, u, v in sorted(arestas):
        if len(aceitas) == n - 1:
            break
        examinadas += 1
        if conjuntos.unir(u, v):
            aceitas.append((peso, u, v))
    return aceitas, examinadas


def prim_denso(D) -> list[tuple[float, int, int]]:
    """Prim em O(n²) sobre a matriz de distâncias, adequado para grafo completo."""
    n = len(D)
    fora = set(range(1, n))
    melhor = {v: (float(D[0][v]), 0) for v in fora}  # v -> (custo, vizinho na árvore)
    arvore = []
    while fora:
        v = min(fora, key=lambda x: melhor[x][0])
        peso, u = melhor[v]
        arvore.append((peso, u, v))
        fora.remove(v)
        for w in fora:
            if D[v][w] < melhor[w][0]:
                melhor[w] = (float(D[v][w]), v)
    return arvore


# ---------------------------------------------------------------- caminhos mínimos

def _buscar(adj, origem: int, destino: int | None, heuristica):
    """Busca com fila de prioridade. Sem heurística é Dijkstra; com heurística é A*.

    Devolve (dist, anterior, fechados), em que `fechados` é a ordem em que os nós
    saíram definitivamente da fila: é a medida de esforço da busca.
    """
    h = heuristica or (lambda _: 0.0)
    dist = {origem: 0.0}
    anterior: dict[int, int] = {}
    fechado: set[int] = set()
    fechados: list[int] = []
    fila = [(h(origem), origem)]
    while fila:
        _, u = heapq.heappop(fila)
        if u in fechado:  # entrada antiga, já superada por uma menor
            continue
        fechado.add(u)
        fechados.append(u)
        if u == destino:
            break
        du = dist[u]
        for v, peso in adj[u]:
            nova = du + peso
            if v not in fechado and nova < dist.get(v, math.inf):
                dist[v] = nova
                anterior[v] = u
                heapq.heappush(fila, (nova + h(v), v))
    return dist, anterior, fechados


def dijkstra(adj, origem: int, destino: int | None = None):
    return _buscar(adj, origem, destino, None)


def a_estrela(adj, origem: int, destino: int, heuristica):
    """A heurística precisa ser consistente: h(u) <= peso(u, v) + h(v) e h(destino) = 0."""
    return _buscar(adj, origem, destino, heuristica)


def dijkstra_multiplas_origens(adj, origens):
    """Um único Dijkstra que parte de várias origens ao mesmo tempo.

    Devolve (dist, dono): a distância até a origem mais próxima e qual é ela.
    """
    dist = {s: 0.0 for s in origens}
    dono = {s: s for s in origens}
    fila = [(0.0, s) for s in origens]
    heapq.heapify(fila)
    fechado: set[int] = set()
    while fila:
        du, u = heapq.heappop(fila)
        if u in fechado:
            continue
        fechado.add(u)
        for v, peso in adj[u]:
            nova = du + peso
            if nova < dist.get(v, math.inf):
                dist[v] = nova
                dono[v] = dono[u]
                heapq.heappush(fila, (nova, v))
    return dist, dono


def reconstruir_caminho(anterior, origem: int, destino: int) -> list[int]:
    """Lista de nós da origem ao destino. Vazia se o destino não foi alcançado."""
    if origem != destino and destino not in anterior:
        return []
    caminho = [destino]
    while caminho[-1] != origem:
        caminho.append(anterior[caminho[-1]])
    return caminho[::-1]
