"""Grafo dirigido da malha viária, respeitando o sentido das vias.

O pyrosm entrega cada trecho uma única vez (u -> v), então as vias de mão
dupla precisam receber também o arco de volta. O peso de cada arco é o
comprimento do trecho segundo o OpenStreetMap (coluna length, em metros,
convertida para km); sem esse campo, cai para o haversine entre as pontas.
Como um trecho de rua nunca é mais curto que a linha reta entre suas pontas,
o haversine segue valendo como heurística admissível para o A*.
"""

from __future__ import annotations

import urllib.request
from pathlib import Path

import numpy as np
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

from src.algoritmos import haversine

RAIZ = Path(__file__).resolve().parent.parent
PBF = RAIZ / "data" / "rn-latest.osm.pbf"
URL = (
    "https://download.openstreetmap.fr/extracts/south-america/brazil/northeast/"
    "rio-grande-do-norte-latest.osm.pbf"
)


def baixar(destino: Path = PBF, url: str = URL) -> Path:
    """Baixa o extrato do estado uma vez e reaproveita o arquivo."""
    if destino.exists():
        return destino
    destino.parent.mkdir(parents=True, exist_ok=True)
    print(f"baixando {url}", flush=True)
    urllib.request.urlretrieve(url, destino)
    return destino


def sentidos(oneway: str | None, junction: str | None) -> tuple[bool, bool]:
    """(pode ir de u para v, pode ir de v para u) a partir das tags do OpenStreetMap."""
    ow = str(oneway).strip().lower()
    if ow in ("-1", "reverse"):
        return False, True
    if ow in ("yes", "true", "1"):
        return True, False
    if ow not in ("no", "false", "0") and str(junction).lower() == "roundabout":
        return True, False  # rotatória sem a tag oneway é de mão única
    return True, True


def montar_adjacencia(coords, trechos) -> list[list[tuple[int, float]]]:
    """coords: [(lon, lat)]; trechos: [(u, v, oneway, junction)] com índices de coords,
    ou [(u, v, oneway, junction, length)] com o comprimento do trecho em metros."""
    melhor: list[dict[int, float]] = [dict() for _ in coords]
    for u, v, oneway, junction, *resto in trechos:
        if u == v:
            continue
        if resto and resto[0] is not None:
            w = float(resto[0]) / 1000.0  # o OSM mede o comprimento da via, em metros
        else:
            w = haversine(coords[u], coords[v])  # malha sintética, sem length
        ida, volta = sentidos(oneway, junction)
        for a, b, permitido in ((u, v, ida), (v, u, volta)):
            if permitido and w < melhor[a].get(b, float("inf")):
                melhor[a][b] = w  # arcos repetidos: fica o menor, nunca a soma
    return [list(d.items()) for d in melhor]


def matriz_esparsa(adj) -> csr_matrix:
    linhas = [u for u, viz in enumerate(adj) for _ in viz]
    colunas = [v for viz in adj for v, _ in viz]
    pesos = [w for viz in adj for _, w in viz]
    return csr_matrix((pesos, (linhas, colunas)), shape=(len(adj), len(adj)))


def maior_componente_forte(coords, adj):
    """Mantém só os nós entre os quais existe rota nos dois sentidos."""
    _, rotulo = connected_components(matriz_esparsa(adj), directed=True, connection="strong")
    manter = np.flatnonzero(rotulo == np.bincount(rotulo).argmax())
    novo = {int(v): i for i, v in enumerate(manter)}
    coords2 = [coords[v] for v in manter]
    adj2 = [[(novo[v], w) for v, w in adj[u] if v in novo] for u in map(int, manter)]
    return coords2, adj2


def carregar_pbf(caminho: Path):
    """Lê o extrato PBF e devolve (coords, adj) da maior componente fortemente conexa."""
    from pyrosm import OSM  # importado aqui: os outros notebooks não precisam do pyrosm

    nos, trechos = OSM(str(caminho)).get_network(network_type="driving", nodes=True)
    coords = list(zip(nos["lon"].astype(float), nos["lat"].astype(float)))
    indice = {int(v): i for i, v in enumerate(nos["id"])}
    vazio = [None] * len(trechos)
    lista = zip(
        (indice[int(u)] for u in trechos["u"]),
        (indice[int(v)] for v in trechos["v"]),
        trechos["oneway"] if "oneway" in trechos else vazio,
        trechos["junction"] if "junction" in trechos else vazio,
        trechos["length"] if "length" in trechos else vazio,
    )
    return maior_componente_forte(coords, montar_adjacencia(coords, lista))


def nos_mais_proximos(coords, pontos) -> tuple[list[int], np.ndarray]:
    """Para cada ponto (lon, lat), o nó de via mais próximo e a distância em km."""
    cos_lat = np.cos(np.radians(np.mean([lat for _, lat in coords])))
    escala = np.array([111.32 * cos_lat, 110.54])
    arvore = cKDTree(np.array(coords) * escala)
    dist, alvo = arvore.query(np.array(pontos) * escala)
    return [int(a) for a in alvo], dist
