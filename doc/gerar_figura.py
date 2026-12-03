"""Gera doc/mapa_rn.tex: contorno do RN, as 167 sedes e a AGM geodésica.

Os dados vem das APIs do IBGE (localidades e malhas), ficam em doc/dados/ e nao
sao baixados de novo enquanto os arquivos existirem.

Uso:
    /caminho/para/.venv/bin/python doc/gerar_figura.py

Dependencias: requests, shapely, networkx.
Os valores do mapa sao geodesicos, em linha reta entre sedes. A distancia
rodoviaria, que o projeto vai usar, e maior.
"""

from __future__ import annotations

import json
import math
import unicodedata
from pathlib import Path

import networkx as nx
import requests
from shapely.geometry import Polygon
from shapely.ops import unary_union

DOC = Path(__file__).resolve().parent
DADOS = DOC / "dados"
IBGE = "https://servicodados.ibge.gov.br/api/v3/malhas/estados/24"

LARGURA_CM = 13.0


def baixar(nome: str, url: str) -> dict:
    DADOS.mkdir(parents=True, exist_ok=True)
    arq = DADOS / nome
    if not arq.exists():
        resposta = requests.get(url, timeout=180)
        resposta.raise_for_status()
        arq.write_text(resposta.text, encoding="utf-8")
    return json.loads(arq.read_text(encoding="utf-8"))


def centroide(feature: dict) -> tuple[float, float]:
    """Centroide da maior parte do poligono, em (lon, lat)."""
    g = feature["geometry"]
    aneis = g["coordinates"] if g["type"] == "Polygon" else [r for p in g["coordinates"] for r in p]
    anel = max(aneis, key=len)
    a = cx = cy = 0.0
    for (x1, y1), (x2, y2) in zip(anel, anel[1:] + anel[:1]):
        f = x1 * y2 - x2 * y1
        a += f
        cx += (x1 + x2) * f
        cy += (y1 + y2) * f
    a *= 0.5
    return cx / (6 * a), cy / (6 * a)


def haversine(lon1: float, lat1: float, lon2: float, lat2: float) -> float:
    raio = 6371.0088
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = p2 - p1
    dl = math.radians(lon2 - lon1)
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * raio * math.asin(math.sqrt(h))


def sem_acento(texto: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", texto) if unicodedata.category(c) != "Mn")


def main() -> None:
    malha = baixar("rn_malhas_municipios.json", f"{IBGE}?formato=application/vnd.geo+json&qualidade=intermediaria&intrarregiao=municipio")
    municipios = baixar("rn_municipios_ibge.json", "https://servicodados.ibge.gov.br/api/v1/localidades/estados/RN/municipios")

    por_codigo = {m["id"]: m for m in municipios}
    sedes = []
    for f in malha["features"]:
        codigo = f["properties"]["codarea"]
        lon, lat = centroide(f)
        sedes.append({"codigo": codigo, "lon": lon, "lat": lat, "nome": por_codigo[int(codigo)]["nome"]})

    grafo = nx.Graph()
    grafo.add_nodes_from(s["codigo"] for s in sedes)
    for i, a in enumerate(sedes):
        for b in sedes[i + 1:]:
            grafo.add_edge(a["codigo"], b["codigo"], w=haversine(a["lon"], a["lat"], b["lon"], b["lat"]))
    agm = nx.minimum_spanning_tree(grafo, weight="w")

    # Polos: a sede do municipio que da nome a cada regiao geografica imediata.
    nome_para_codigo = {sem_acento(s["nome"]).lower(): s["codigo"] for s in sedes}
    nome_para_codigo["acu"] = nome_para_codigo["assu"]
    polos = {}
    for m in municipios:
        regiao = m["regiao-imediata"]
        for parte in regiao["nome"].split(" - "):
            codigo = nome_para_codigo.get(sem_acento(parte).lower())
            if codigo:
                polos[regiao["id"]] = codigo
                break
    polos = sorted(set(polos.values()), key=lambda c: next(s["nome"] for s in sedes if s["codigo"] == c))

    # Contorno do estado: uniao dos 167 poligonos, simplificada para o desenho.
    estado = unary_union(
        [Polygon(f["geometry"]["coordinates"][0]) if f["geometry"]["type"] == "Polygon"
         else unary_union([Polygon(p[0]) for p in f["geometry"]["coordinates"]])
         for f in malha["features"]]
    ).simplify(0.004)

    lon0 = min(s["lon"] for s in sedes)
    lon1 = max(s["lon"] for s in sedes)
    lat0 = min(s["lat"] for s in sedes)
    lat1 = max(s["lat"] for s in sedes)
    escala = LARGURA_CM / (lon1 - lon0)

    def xy(lon: float, lat: float) -> tuple[float, float]:
        return round((lon - lon0) * escala, 3), round((lat - lat0) * escala, 3)

    contorno = " -- ".join(f"({x:.3f},{y:.3f})" for x, y in (xy(lon, lat) for lon, lat in estado.exterior.coords))
    por_nome = {s["codigo"]: s for s in sedes}
    segmentos = " ".join(
        "({:.3f},{:.3f})--({:.3f},{:.3f})".format(*xy(por_nome[u]["lon"], por_nome[u]["lat"]),
                                                 *xy(por_nome[v]["lon"], por_nome[v]["lat"]))
        for u, v in agm.edges()
    )
    pontos = " ".join("({:.3f},{:.3f})".format(*xy(s["lon"], s["lat"])) for s in sedes)
    marcadores = "\n".join(
        "  \\node[polo] at ({:.3f},{:.3f}) {{{}}};".format(*xy(por_nome[c]["lon"], por_nome[c]["lat"]), i + 1)
        for i, c in enumerate(polos)
    )

    saida = f"""% Gerado por doc/gerar_figura.py. Nao editar a mao.
% Sedes: centroides dos poligonos municipais do IBGE (qualidade intermediaria).
% Arestas: arvore geradora minima sobre distancia geodesica entre sedes.
\\begin{{tikzpicture}}
  \\draw[contorno] {contorno} -- cycle;
  \\draw[agm] {segmentos};
  \\draw[sede] plot[only marks,mark=*,mark size=1.1pt,mark options={{fill=cinza,draw=cinza}}] coordinates {{{pontos}}};
{marcadores}
\\end{{tikzpicture}}
"""
    (DOC / "mapa_rn.tex").write_text(saida, encoding="utf-8")

    total = sum(d["w"] for _, _, d in agm.edges(data=True))
    print(f"mapa_rn.tex: {len(sedes)} sedes, {agm.number_of_edges()} arestas, AGM {total:.1f} km geodesicos")
    print("polos:", ", ".join(f"{i + 1}={por_nome[c]['nome']}" for i, c in enumerate(polos)))


if __name__ == "__main__":
    main()
