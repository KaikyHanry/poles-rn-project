"""Malha viária do Rio Grande do Norte a partir do extrato PBF do OpenStreetMap.

O OSMnx baixa do Overpass, que estava indisponível (502 no servidor principal e base
quebrada nos espelhos). O extrato PBF do estado é menor, não depende do Overpass e é
lido pelo pyrosm.

Uso:
    ../.venv/bin/python -c "from src.malha import grafo; g = grafo(); print(g)"

O arquivo data/rn-latest.osm.pbf é baixado uma vez e reaproveitado.
"""

from __future__ import annotations

import urllib.request
from pathlib import Path

import networkx as nx
from pyrosm import OSM

RAIZ = Path(__file__).resolve().parent.parent
PBF = RAIZ / "data" / "rn-latest.osm.pbf"
URL = (
    "https://download.openstreetmap.fr/extracts/south-america/brazil/northeast/"
    "rio-grande-do-norte-latest.osm.pbf"
)


def baixar(destino: Path = PBF, url: str = URL) -> Path:
    """Baixa o extrato do estado se ele ainda não existir."""
    if destino.exists():
        return destino
    destino.parent.mkdir(parents=True, exist_ok=True)
    print(f"baixando {url}", flush=True)
    urllib.request.urlretrieve(url, destino)
    return destino


def grafo(caminho: Path = PBF) -> nx.DiGraph:
    """Grafo dirigido da malha viária: nós com (x, y) em graus, arestas com comprimento em metros."""
    osm = OSM(str(baixar(caminho)))
    nos, arestas = osm.get_network(network_type="driving", nodes=True)

    g = nx.DiGraph()
    g.add_nodes_from(
        (int(r.id), {"x": float(r.lon), "y": float(r.lat)})
        for r in nos.itertuples()
    )
    for r in arestas.itertuples():
        u, v, w = int(r.u), int(r.v), float(r.length)
        if u == v:
            continue
        if g.has_edge(u, v) and g[u][v]["length"] <= w:
            continue
        g.add_edge(u, v, length=w)
    return g


def maior_componente(g: nx.DiGraph) -> nx.DiGraph:
    """Maior componente fracamente conexo, para que toda rota entre sedes exista."""
    maior = max(nx.weakly_connected_components(g), key=len)
    return g.subgraph(maior).copy()


if __name__ == "__main__":
    bruto = grafo()
    print(f"malha bruta: {bruto.number_of_nodes()} nós, {bruto.number_of_edges()} arestas")
    print(f"comprimento somado: {sum(d['length'] for _, _, d in bruto.edges(data=True)) / 1000:.0f} km")
    limpo = maior_componente(bruto)
    print(f"maior componente: {limpo.number_of_nodes()} nós, {limpo.number_of_edges()} arestas")
    print(f"componentes descartados: {nx.number_weakly_connected_components(bruto) - 1}")
