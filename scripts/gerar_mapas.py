"""Gera as figuras TikZ do projeto a partir de src/.

Substitui relatorios/gerar_figura.py e relatorios/gerar_mapa_rodoviario.py. A base dos pontos
é escolhida na linha de comando:

    ../.venv/bin/python scripts/gerar_mapas.py --base sede
    ../.venv/bin/python scripts/gerar_mapas.py --base centroide --saida-dir /tmp/baseline

Com --base sede, grava relatorios/mapa_rn_sede.tex e relatorios/mapa_rn_rodoviario_sede.tex,
que são as figuras do resultado final. Com --base centroide, gera apenas figuras exploratórias
em outro diretório.

A figura geodésica usa Kruskal próprio sobre a matriz de haversine. A rodoviária
lê o PBF do estado com src.rede_viaria, liga cada ponto ao nó de via mais próximo,
calcula a matriz com o Dijkstra do SciPy e desenha a união dos caminhos mínimos
das arestas da AGM. O custo dos arcos é o length do OSM, em km.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
from scipy.sparse.csgraph import dijkstra
from shapely.geometry import LineString, Polygon
from shapely.ops import unary_union

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from src.algoritmos import arestas_do_grafo_completo, haversine, kruskal  # noqa: E402
from src.municipios import (DADOS_IBGE, carregar, garantir_dados, matriz_geodesica,  # noqa: E402
                            polos_ibge)
from src.rede_viaria import baixar, carregar_pbf, matriz_esparsa, nos_mais_proximos  # noqa: E402

LARGURA_CM = 13.0


def contorno_do_estado(xy) -> str:
    malha = json.loads((DADOS_IBGE / "rn_malhas_municipios.json").read_text(encoding="utf-8"))
    estado = unary_union([
        Polygon(f["geometry"]["coordinates"][0]) if f["geometry"]["type"] == "Polygon"
        else unary_union([Polygon(p[0]) for p in f["geometry"]["coordinates"]])
        for f in malha["features"]
    ]).simplify(0.004)
    return " -- ".join(f"({x:.3f},{y:.3f})" for x, y in (xy(lon, lat) for lon, lat in estado.exterior.coords))


def escala(pontos):
    lon = [p[0] for p in pontos]
    lat = [p[1] for p in pontos]
    lon0, lon1 = min(lon), max(lon)
    lat0, lat1 = min(lat), max(lat)
    fator = LARGURA_CM / (lon1 - lon0)

    def xy(lo, la):
        return round((lo - lon0) * fator, 3), round((la - lat0) * fator, 3)

    return xy


def escrever_geodesica(saida: Path, base: str) -> dict:
    municipios = carregar()
    pontos = [m[base] for m in municipios]
    nomes = [m["nome"] for m in municipios]
    n = len(municipios)
    D = matriz_geodesica(pontos)
    arvore, examinadas = kruskal(n, arestas_do_grafo_completo(D))
    xy = escala(pontos)
    contorno = contorno_do_estado(xy)

    polos = sorted(polos_ibge(municipios).values(), key=lambda i: nomes[i])
    segmentos = " ".join(
        "({:.3f},{:.3f})--({:.3f},{:.3f})".format(*xy(*pontos[u]), *xy(*pontos[v]))
        for _, u, v in arvore
    )
    pontos_txt = " ".join("({:.3f},{:.3f})".format(*xy(*p)) for p in pontos)
    marcadores = "\n".join(
        "  \\node[polo] at ({:.3f},{:.3f}) {{{}}};".format(*xy(*pontos[c]), i + 1)
        for i, c in enumerate(polos)
    )
    texto = f"""% Gerado por scripts/gerar_mapas.py. Nao editar a mao.
% Base dos pontos: {base} ({"centroides" if base == "centroide" else "sedes municipais"}).
% Arestas: arvore geradora minima sobre distancia geodesica.
\\begin{{tikzpicture}}
  \\draw[contorno] {contorno} -- cycle;
  \\draw[agm] {segmentos};
  \\draw[sede] plot[only marks,mark=*,mark size=1.1pt,mark options={{fill=cinza,draw=cinza}}] coordinates {{{pontos_txt}}};
{marcadores}
\\end{{tikzpicture}}
"""
    destino = saida / ("mapa_rn.tex" if base == "centroide" else "mapa_rn_sede.tex")
    destino.write_text(texto, encoding="utf-8")
    total = sum(w for w, _, _ in arvore)
    graus = np.bincount([x for _, u, v in arvore for x in (u, v)], minlength=n)
    print(f"{destino.name}: {n} pontos, {len(arvore)} arestas, AGM {total:.1f} km, "
          f"{int((graus == 1).sum())} folhas, {examinadas} arestas examinadas")
    print("polos:", ", ".join(f"{i + 1}={nomes[c]}" for i, c in enumerate(polos)))
    return {"total": total, "arestas": len(arvore), "examinadas": examinadas}


def caminhos_da_uniao(coords, adj, D_dir, alvo, arvore, A) -> tuple[list[list[int]], float]:
    """Une os caminhos mínimos das arestas da AGM e devolve polilinhas e comprimento único."""
    usados: dict[tuple[int, int], float] = {}
    for w, u, v in arvore:
        a, b = (u, v) if D_dir[u, v] <= D_dir[v, u] else (v, u)
        s, t = alvo[a], alvo[b]
        pred = dijkstra(A, directed=True, indices=s, return_predecessors=True)[1]
        caminho = [int(t)]
        while caminho[-1] != int(s):
            caminho.append(int(pred[caminho[-1]]))
        caminho = caminho[::-1]
        for p, q in zip(caminho, caminho[1:]):
            chave = (min(p, q), max(p, q))
            if chave not in usados:
                usados[chave] = dict(adj[p]).get(q, haversine(coords[p], coords[q]))

    por_no: dict[int, list[int]] = {}
    for a, b in usados:
        por_no.setdefault(a, []).append(b)
        por_no.setdefault(b, []).append(a)

    vis, polilinhas = set(), []
    for a, b in usados:
        if (a, b) in vis:
            continue
        caminho = [a, b]
        vis.add((a, b))
        atual, ant = b, a
        while len(por_no.get(atual, [])) == 2:
            nxt = [z for z in por_no[atual] if z != ant][0]
            chave = (min(atual, nxt), max(atual, nxt))
            if chave in vis:
                break
            vis.add(chave)
            caminho.append(nxt)
            ant, atual = atual, nxt
        linha = LineString([coords[i] for i in caminho]).simplify(0.0015, preserve_topology=False)
        coords_linha = list(linha.coords)
        if len(coords_linha) >= 2:
            polilinhas.append(coords_linha)
    return polilinhas, sum(usados.values())


def escrever_rodoviaria(saida: Path, base: str, caminho_pbf: Path) -> dict:
    municipios = carregar()
    pontos = [m[base] for m in municipios]
    n = len(pontos)
    coords, adj = carregar_pbf(caminho_pbf)
    alvo, snap = nos_mais_proximos(coords, pontos)
    A = matriz_esparsa(adj)

    D_dir = np.array([dijkstra(A, directed=True, indices=s)[alvo] for s in alvo])
    D = np.minimum(D_dir, D_dir.T)
    assert np.isfinite(D).all(), "matriz rodoviária com pares inalcançáveis"
    arvore, examinadas = kruskal(n, arestas_do_grafo_completo(D))
    total = sum(w for w, _, _ in arvore)

    xy = escala(pontos)
    contorno = contorno_do_estado(xy)
    polilinhas, uniao = caminhos_da_uniao(coords, adj, D_dir, alvo, arvore, A)

    pontos_txt = " ".join("({:.3f},{:.3f})".format(*xy(*p)) for p in pontos)
    desenho_txt = "\n".join(
        "  \\draw[agm] " + " -- ".join(f"({x:.3f},{y:.3f})" for x, y in (xy(*p) for p in linha)) + ";"
        for linha in polilinhas
    )
    texto = f"""% Gerado por scripts/gerar_mapas.py. Nao editar a mao.
% Base dos pontos: {base} ({"centroides" if base == "centroide" else "sedes municipais"}).
% Arestas: caminhos minimos reais (malha OSM, mao unica respeitada) para as 166 arestas da AGM.
\\begin{{tikzpicture}}
  \\draw[contorno] {contorno} -- cycle;
{desenho_txt}
  \\draw[sede] plot[only marks,mark=*,mark size=1.1pt,mark options={{fill=cinza,draw=cinza}}] coordinates {{{pontos_txt}}};
\\end{{tikzpicture}}
"""
    destino = saida / ("mapa_rn_rodoviario.tex" if base == "centroide"
                       else "mapa_rn_rodoviario_sede.tex")
    destino.write_text(texto, encoding="utf-8")
    print(f"{destino.name}: {n} pontos, AGM {total:.1f} km, {examinadas} arestas examinadas, "
          f"snap mediano {np.median(snap) * 1000:.0f} m, máximo {snap.max() * 1000:.0f} m, "
          f"união {uniao:.1f} km")
    return {"total": total, "examinadas": examinadas, "uniao": uniao}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", choices=("sede", "centroide"), default="sede")
    parser.add_argument("--saida-dir", type=Path, default=RAIZ / "relatorios")
    parser.add_argument("--pbf", type=Path, default=None)
    parser.add_argument("--sem-rodoviario", action="store_true", help="gera só a figura geodésica")
    args = parser.parse_args()
    args.saida_dir.mkdir(parents=True, exist_ok=True)
    garantir_dados()

    escrever_geodesica(args.saida_dir, args.base)
    if args.sem_rodoviario:
        return
    pbf = args.pbf or baixar()
    escrever_rodoviaria(args.saida_dir, args.base, pbf)


if __name__ == "__main__":
    main()
