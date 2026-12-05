"""Exporta as rotas curadas com o traçado real da malha viária para a página web.

As 8 rotas são as mesmas comparadas no notebook 02. Para cada par, calcula
Dijkstra e A* com as implementações próprias, guarda a geometria simplificada
do caminho e os contadores de nós visitados. O resultado vai para
docs/data/rotas.json, que a página consome sem precisar do PBF.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from shapely.geometry import LineString

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from src.algoritmos import a_estrela, dijkstra, haversine, reconstruir_caminho  # noqa: E402
from src.municipios import carregar  # noqa: E402
from src.rede_viaria import (baixar, carregar_pbf, matriz_esparsa,  # noqa: E402
                             nos_mais_proximos)

PARES = [
    ("Natal", "Parnamirim"),
    ("Natal", "Mossoró"),
    ("Natal", "Caicó"),
    ("Natal", "Pau dos Ferros"),
    ("Mossoró", "Caicó"),
    ("Caicó", "Currais Novos"),
    ("Touros", "Baraúna"),
    ("Venha-Ver", "Natal"),
]

SAIDA = RAIZ / "docs" / "data" / "rotas.json"


def simplificar(coords, caminho, maximo=80):
    linha = LineString([coords[i] for i in caminho])
    linha = linha.simplify(0.0015, preserve_topology=False)
    pontos = [[round(lon, 4), round(lat, 4)] for lon, lat in linha.coords]
    if pontos[0] != list(coords[caminho[0]]):
        pontos.insert(0, [round(coords[caminho[0]][0], 4), round(coords[caminho[0]][1], 4)])
    if pontos[-1] != list(coords[caminho[-1]]):
        pontos.append([round(coords[caminho[-1]][0], 4), round(coords[caminho[-1]][1], 4)])
    if len(pontos) > maximo:  # amostragem uniforme, mantendo as pontas
        passo = max(1, len(pontos) // maximo)
        pontos = pontos[::passo] + [pontos[-1]]
    return pontos


def main() -> None:
    municipios = carregar()
    nomes = [m["nome"] for m in municipios]
    pontos = [m["sede"] for m in municipios]
    indice = {nome: i for i, nome in enumerate(nomes)}

    coords, adj = carregar_pbf(baixar())
    alvo, _ = nos_mais_proximos(coords, pontos)
    A = matriz_esparsa(adj)

    rotas = []
    for origem, destino in PARES:
        s, t = alvo[indice[origem]], alvo[indice[destino]]
        dist_d, _, vis_d = dijkstra(adj, s, t)
        dist_a, anterior, vis_a = a_estrela(adj, s, t, lambda v: haversine(coords[v], coords[t]))
        assert abs(dist_d[t] - dist_a[t]) < 1e-6
        caminho = reconstruir_caminho(anterior, s, t)
        rotas.append({
            "rota": f"{origem} - {destino}",
            "origem": origem,
            "destino": destino,
            "km": round(dist_d[t], 2),
            "reta_km": round(haversine(coords[s], coords[t]), 2),
            "dijkstra": len(vis_d),
            "a_estrela": len(vis_a),
            "linha": simplificar(coords, caminho),
        })
        print(f"{origem:16} {destino:16} {dist_d[t]:7.1f} km  "
              f"Dijkstra {len(vis_d):9,}  A* {len(vis_a):9,}  linha {len(rotas[-1]['linha'])} pts")

    SAIDA.parent.mkdir(parents=True, exist_ok=True)
    SAIDA.write_text(json.dumps(rotas, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"{SAIDA.relative_to(RAIZ)}  {SAIDA.stat().st_size / 1024:.1f} kB")


if __name__ == "__main__":
    main()
