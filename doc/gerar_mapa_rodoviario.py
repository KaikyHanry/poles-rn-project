"""Gera doc/mapa_rn_rodoviario.tex: AGM com pesos rodoviários sobre a malha real.

A malha vem do extrato PBF do estado, lida com pyrosm. Cada trecho vira um arco
u->v e, quando a via não é mão única, também o arco de volta. Cada centroide é
ligado ao nó de via mais próximo e as distâncias saem de Dijkstra.

Como o custo do projeto é simétrico, cada par usa o menor dos dois sentidos.

Uso:
    ../.venv/bin/python doc/gerar_mapa_rodoviario.py

Dependências: pyrosm, scipy, shapely.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
import scipy.sparse as sp
from pyrosm import OSM
from scipy.sparse.csgraph import dijkstra
from scipy.spatial import cKDTree
from shapely.geometry import LineString, Polygon, shape
from shapely.ops import unary_union

DOC = Path(__file__).resolve().parent
RAIZ = DOC.parent
PBF = RAIZ / "data" / "rn-latest.osm.pbf"
LARGURA_CM = 13.0

# --- dados municipais ---
malhas = json.loads((DOC / "dados" / "rn_malhas_municipios.json").read_text())["features"]
locs = json.loads((DOC / "dados" / "rn_municipios_ibge.json").read_text())
nome = {str(m["id"]): m["nome"] for m in locs}
cent, codigos = [], []
for f in malhas:
    c = shape(f["geometry"]).centroid
    cent.append([c.x, c.y])
    codigos.append(f["properties"]["codarea"])
cent = np.array(cent)
n = len(cent)

# --- malha dirigida, respeitando mão única ---
osm = OSM(str(PBF))
nos_df, ar = osm.get_network(network_type="driving", nodes=True)
ids = nos_df["id"].to_numpy()
idx = {int(v): i for i, v in enumerate(ids)}
u = ar["u"].map(idx).to_numpy()
v = ar["v"].map(idx).to_numpy()
w = ar["length"].to_numpy(float)
ow = ar["oneway"].fillna("no").astype(str).str.lower().to_numpy()
ida = ~np.isin(ow, ["-1", "reverse"])
volta = np.isin(ow, ["no", "false", "0", "reversible"])
A = sp.csr_matrix((np.concatenate([w[ida], w[volta]]),
                   (np.concatenate([u[ida], v[volta]]),
                    np.concatenate([v[ida], u[volta]]))), shape=(len(ids), len(ids)))
AT = A.T.tocsr()
print("arcos dirigidos:", A.nnz, "| oneway yes:", (ow == "yes").sum())

# --- centroide -> nó de via mais próximo ---
lon = nos_df["lon"].to_numpy()
lat = nos_df["lat"].to_numpy()
lat0 = math.radians(lat.mean())
px = np.column_stack([lon * math.cos(lat0) * 111320.0, lat * 110540.0])
q = np.column_stack([cent[:, 0] * math.cos(lat0) * 111320.0, cent[:, 1] * 110540.0])
dist, alvo = cKDTree(px).query(q)
alvo = np.asarray(alvo)
print("snap: mediana %.0f m, max %.0f m" % (np.median(dist), dist.max()))

# --- matriz dirigida e custo simétrico = menor sentido ---
Dout = np.zeros((n, n))
Drev = np.zeros((n, n))
for i in range(n):
    Dout[i] = dijkstra(A, directed=True, indices=int(alvo[i]))[alvo]
    Drev[i] = dijkstra(AT, directed=True, indices=int(alvo[i]))[alvo]  # j -> i
Dout /= 1000
Drev /= 1000
D = np.minimum(Dout, Drev)
sentido = Dout <= Drev
assert np.isfinite(D).all()
dif = np.abs(Dout - Drev)[np.triu_indices(n, 1)]
print("assimetria: mediana %.2f km, p90 %.2f, max %.2f" % (
    np.median(dif), np.percentile(dif, 90), dif.max()))

# --- Kruskal ---
def kruskal(M):
    e = sorted((M[i, j], i, j) for i in range(len(M)) for j in range(i + 1, len(M)))
    pai = list(range(len(M)))
    def find(x):
        while pai[x] != x:
            pai[x] = pai[pai[x]]
            x = pai[x]
        return x
    total, usadas, exam, grau = 0.0, [], 0, np.zeros(len(M), int)
    for wt, a, b in e:
        exam += 1
        ra, rb = find(a), find(b)
        if ra != rb:
            pai[ra] = rb
            total += wt
            usadas.append((a, b))
            grau[a] += 1
            grau[b] += 1
            if len(usadas) == len(M) - 1:
                break
    return total, usadas, exam, grau

total, arestas, exam, grau = kruskal(D)
comp = [D[a, b] for a, b in arestas]
k = int(np.argmax(comp))
print("AGM %.1f km | %d arestas | examina %d | folhas %d | mediana %.1f | maior %.1f (%s-%s)" % (
    total, len(arestas), exam, (grau == 1).sum(), np.median(comp), comp[k],
    nome[codigos[arestas[k][0]]], nome[codigos[arestas[k][1]]]))

# --- caminhos reais de cada aresta, no sentido mais curto ---
usados = set()
for a, b in arestas:
    s, t = (alvo[a], alvo[b]) if sentido[a, b] else (alvo[b], alvo[a])
    pred = dijkstra(A, directed=True, indices=int(s), return_predecessors=True)[1]
    x = int(t)
    while x != int(s) and x >= 0:
        p = int(pred[x])
        if p < 0:
            raise RuntimeError(f"sem caminho {s}->{t}")
        usados.add((min(p, x), max(p, x)))
        x = p
print("segmentos únicos da rede:", len(usados))

# --- escala e contorno ---
lon0, lon1 = cent[:, 0].min(), cent[:, 0].max()
lat0b, lat1 = cent[:, 1].min(), cent[:, 1].max()
esc = LARGURA_CM / (lon1 - lon0)

def xy(lo, la):
    return round((lo - lon0) * esc, 3), round((la - lat0b) * esc, 3)

estado = unary_union([
    Polygon(f["geometry"]["coordinates"][0]) if f["geometry"]["type"] == "Polygon"
    else unary_union([Polygon(p[0]) for p in f["geometry"]["coordinates"]])
    for f in malhas
]).simplify(0.004)
contorno = " -- ".join(f"({x:.3f},{y:.3f})" for x, y in (xy(lo, la) for lo, la in estado.exterior.coords))

# --- trechos: agrupa segmentos consecutivos e simplifica para o desenho ---
por_no = {}
for a, b in usados:
    por_no.setdefault(a, []).append(b)
    por_no.setdefault(b, []).append(a)
vis, desenho, pontos = set(), [], 0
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
    linha = LineString([(lon[i], lat[i]) for i in caminho]).simplify(0.0015, preserve_topology=False)
    coords = list(linha.coords)
    if len(coords) < 2:
        continue
    pontos += len(coords)
    desenho.append(" -- ".join(f"({x:.3f},{y:.3f})" for x, y in (xy(lo, la) for lo, la in coords)))
print("polilinhas:", len(desenho), "pontos:", pontos)

sedes = " ".join("({:.3f},{:.3f})".format(*xy(lo, la)) for lo, la in cent)
desenho_txt = "\n".join(f"  \\draw[agm] {t};" for t in desenho)
saida = f"""% Gerado por doc/gerar_mapa_rodoviario.py. Nao editar a mao.
% Arestas: caminhos minimos reais (malha OSM, mao unica respeitada) para as 166 arestas da AGM.
\\begin{{tikzpicture}}
  \\draw[contorno] {contorno} -- cycle;
{desenho_txt}
  \\draw[sede] plot[only marks,mark=*,mark size=1.1pt,mark options={{fill=cinza,draw=cinza}}] coordinates {{{sedes}}};
\\end{{tikzpicture}}
"""
destino = DOC / "mapa_rn_rodoviario.tex"
destino.write_text(saida)
print("figura:", destino.name, round(destino.stat().st_size / 1024), "KB")
