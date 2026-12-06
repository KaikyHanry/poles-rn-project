"""Confere os algoritmos próprios contra o NetworkX.

Execute na raiz do repositório:  python -m pytest tests
"""

import json
import random
from pathlib import Path

import networkx as nx
import numpy as np
import pytest

from src.algoritmos import (a_estrela, arestas_do_grafo_completo, dijkstra,
                            dijkstra_multiplas_origens, haversine, kruskal,
                            prim_denso, reconstruir_caminho)
from src.municipios import carregar, matriz_geodesica, polos_ibge
from src.polos import custo_da_rede, k_mediana
from src.rede_viaria import maior_componente_forte, montar_adjacencia, sentidos


def grade_aleatoria(semente=0, lado=20):
    """Quadriculado de ruas perto de Natal, com mãos únicas sorteadas."""
    sorteio = random.Random(semente)
    coords = [(-35.3 + 0.01 * x + sorteio.uniform(-.003, .003),
               -5.9 + 0.01 * y + sorteio.uniform(-.003, .003))
              for y in range(lado) for x in range(lado)]
    trechos = []
    for y in range(lado):
        for x in range(lado):
            u = y * lado + x
            vizinhos = ([u + 1] if x + 1 < lado else []) + ([u + lado] if y + 1 < lado else [])
            for v in vizinhos:
                trechos.append((u, v, sorteio.choice(["no", "no", "no", "yes", "-1"]), None))
    return maior_componente_forte(coords, montar_adjacencia(coords, trechos))


def para_networkx(adj):
    g = nx.DiGraph()
    g.add_nodes_from(range(len(adj)))
    g.add_weighted_edges_from((u, v, w) for u, viz in enumerate(adj) for v, w in viz)
    return g


def test_sentidos_das_vias():
    assert sentidos(None, None) == (True, True)
    assert sentidos("yes", None) == (True, False)
    assert sentidos("-1", None) == (False, True)
    assert sentidos(None, "roundabout") == (True, False)
    assert sentidos("no", "roundabout") == (True, True)


@pytest.mark.parametrize("semente", range(5))
def test_dijkstra_e_a_estrela(semente):
    coords, adj = grade_aleatoria(semente)
    g = para_networkx(adj)
    sorteio = random.Random(semente)
    for _ in range(30):
        s, t = sorteio.sample(range(len(adj)), 2)
        esperado = nx.dijkstra_path_length(g, s, t)
        dist_d, ant_d, fechados_d = dijkstra(adj, s, t)
        dist_a, ant_a, fechados_a = a_estrela(adj, s, t, lambda v: haversine(coords[v], coords[t]))
        assert dist_d[t] == pytest.approx(esperado)
        assert dist_a[t] == pytest.approx(esperado)
        assert len(fechados_a) <= len(fechados_d)
        caminho = reconstruir_caminho(ant_a, s, t)
        assert nx.path_weight(g, caminho, "weight") == pytest.approx(esperado)


def test_multiplas_origens():
    _, adj = grade_aleatoria(7)
    origens = [0, len(adj) // 2, len(adj) - 1]
    dist, dono = dijkstra_multiplas_origens(adj, origens)
    separados = {s: dijkstra(adj, s)[0] for s in origens}
    for v in range(len(adj)):
        assert dist[v] == pytest.approx(min(separados[s][v] for s in origens))
        assert separados[dono[v]][v] == pytest.approx(dist[v])


def test_kruskal_e_prim_nas_sedes():
    D = matriz_geodesica([m["sede"] for m in carregar()])
    aceitas, _ = kruskal(len(D), arestas_do_grafo_completo(D))
    g = nx.Graph()
    g.add_weighted_edges_from((u, v, w) for w, u, v in arestas_do_grafo_completo(D))
    esperado = nx.minimum_spanning_tree(g).size(weight="weight")
    assert len(aceitas) == len(D) - 1
    assert sum(w for w, _, _ in aceitas) == pytest.approx(esperado)
    assert sum(w for w, _, _ in prim_denso(D)) == pytest.approx(esperado)


def test_dados_e_polos():
    municipios = carregar()
    assert len(municipios) == 167
    assert len(polos_ibge(municipios)) == 11
    D = matriz_geodesica([m["sede"] for m in municipios])
    # com um polo por município, a rede em polos vira a própria árvore mínima
    arvore, _ = kruskal(len(D), arestas_do_grafo_completo(D))
    assert custo_da_rede(D, list(range(len(D))))["total"] == pytest.approx(sum(w for w, _, _ in arvore))
    assert len(set(k_mediana(D, 11))) == 11
    assert np.allclose(D, D.T)


def test_agm_geodesica_das_sedes():
    """A AGM sobre as sedes vale 2.277,596 km: o número publicado em agm_geodesica.json."""
    D = matriz_geodesica([m["sede"] for m in carregar()])
    total = sum(w for w, _, _ in kruskal(len(D), arestas_do_grafo_completo(D))[0])
    assert total == pytest.approx(2277.596, abs=0.01)


def test_saida_publicada():
    """docs/data/ precisa conter os JSON que a página consome, com o conteúdo esperado."""
    saida = Path(__file__).resolve().parent.parent / "docs" / "data"
    for nome in ("sedes.json", "agm_geodesica.json", "polos.json", "rodoviario.json",
                 "rotas.json", "tracados.json"):
        assert (saida / nome).is_file(), f"faltou docs/data/{nome}"
    sedes = json.loads((saida / "sedes.json").read_text(encoding="utf-8"))
    assert len(sedes) == 167
    # o mapa da página usa o centroide quando a base é "centroides"
    for sede in sedes:
        assert len(sede["centroide"]) == 2
        assert haversine((sede["lon"], sede["lat"]), sede["centroide"]) < 30
    agm = json.loads((saida / "agm_geodesica.json").read_text(encoding="utf-8"))
    assert len(agm["arestas"]) == 166
    assert len(agm["arestas_centroide"]) == 166
    polos = json.loads((saida / "polos.json").read_text(encoding="utf-8"))
    assert set(polos) == {"ibge", "k_mediana", "k_centro", "k_centro_variacao"}
    assert len(polos["k_mediana"]) == 30 and len(polos["k_centro"]) == 30
    total, raio = polos["k_centro_variacao"]["total"], polos["k_centro_variacao"]["raio"]
    assert total[0] < total[1] and raio[0] < raio[1]
    for cenario in (polos["ibge"], polos["k_centro"][10]):
        assert cenario["estrelas"] + cenario["espinha"] == cenario["total"]
        assert len(cenario["arestas_espinha"]) == len(cenario["polos"]) - 1
    rodoviario = json.loads((saida / "rodoviario.json").read_text(encoding="utf-8"))
    assert len(json.loads(json.dumps(rodoviario["matriz_km"]))) == 167
    serie = rodoviario["uniao_por_aresta"]
    assert len(serie) == 166
    assert serie[-1] == rodoviario["uniao_km"]
    assert all(a <= b for a, b in zip(serie, serie[1:]))
    tracados = json.loads((saida / "tracados.json").read_text(encoding="utf-8"))
    n = tracados["n"]
    assert n == 167 and tracados["escala"] == 1000
    assert len(tracados["linhas"]) == n * (n - 1) // 2
    linhas = tracados["linhas"]
    assert all(len(linha) >= 2 for linha in linhas)
    sede = json.loads((saida / "sedes.json").read_text(encoding="utf-8"))
    x, y = linhas[0][0][0] / tracados["escala"], linhas[0][0][1] / tracados["escala"]
    # o primeiro ponto é o nó de via mais próximo de uma das duas pontas do par (0, 1)
    assert min(max(abs(x - s["lon"]), abs(y - s["lat"])) for s in sede[:2]) < 0.05


def test_bootstrap_dos_notebooks(tmp_path):
    """O helper encontra a raiz e grava JSON em docs/data/."""
    from src.notebook import achar_raiz, gravar, preparar

    raiz, saida = preparar(Path(__file__).resolve().parent)
    assert (raiz / "src" / "algoritmos.py").is_file()
    assert saida == raiz / "docs" / "data"
    assert achar_raiz(raiz / "tests") == raiz

    destino = tmp_path / "docs" / "data"
    destino.mkdir(parents=True)
    gravar(destino, "teste.json", {"ok": True})
    assert json.loads((destino / "teste.json").read_text(encoding="utf-8")) == {"ok": True}
