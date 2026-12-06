# Polos regionais e rede de custo mínimo para os 167 municípios do RN

Projeto final de DCA3702 (Algoritmos e Estrutura de Dados II, UFRN).

**Tema:** polos regionais e rede de custo mínimo para os 167
municípios do Rio Grande do Norte.

**Link da página:** https://kaikyhanry.github.io/poles-rn-project/

## O problema

Serviços e infraestrutura se concentram em poucas sedes do estado, e os outros municípios dependem
de um trecho de estrada até uma delas. O projeto modela as 167 sedes municipais como nós de um grafo
completo e responde a três perguntas:

1. Qual é o comprimento mínimo de rede que conecta as 167 sedes? (Kruskal sobre a matriz de
   distâncias)
2. Quanto a malha viária real encarece essa árvore em relação à linha reta? (Dijkstra em 167 origens,
   A* como comparação de esforço de busca e união dos caminhos)
3. Quanto custa organizar a rede em polos regionais, e onde os polos deveriam estar? (partição do
   estado em regiões e Kruskal sobre os polos)

## Resultados

Os números ficam nos notebooks, na base com **sedes municipais**: árvore geodésica de 2.277,6 km,
árvore rodoviária de 2.918,6 km e os cenários de polo. As figuras saem de `src/graficos.py`, e os
JSON que a página lê são gravados em `docs/data/`.

## Página

A versão interativa está em <https://kaikyhanry.github.io/poles-rn-project/>. Ela anima o Kruskal
nas bases com sedes e com centroides, alterna a árvore geodésica e a rodoviária, mostra os cenários
de polo com slider de k e desenha as rotas: oito pares com contagem de nós de Dijkstra e de A*, e a
consulta livre entre quaisquer duas sedes, com o traçado do menor caminho sobre as vias. Roda sem
build: `cd docs && python3 -m http.server 8000` reproduz a mesma página localmente.

## Código e notebooks

- `src/` — algoritmos próprios (`algoritmos.py`: Kruskal, Prim, Dijkstra, A*, Dijkstra de múltiplas
  origens), carga dos municípios (`municipios.py`), malha viária do PBF (`rede_viaria.py`), polos e
  custo da rede (`polos.py`), traçados publicados na página (`rotas.py`), figuras (`graficos.py`) e
  bootstrap dos notebooks (`notebook.py`).
- `notebooks/` — 01 árvore geradora mínima, 02 Dijkstra e A* na malha viária, 03 polos regionais.
  Rodam no Colab ou localmente; as dependências estão em `requirements.txt`.
- `scripts/` — `exportar_rotas.py`, que gera `docs/data/rotas.json` com as 8 rotas curadas.
- `tests/` — `python -m pytest tests` confere os algoritmos contra o NetworkX, o bootstrap dos
  notebooks e a integridade dos JSON publicados em `docs/data/`.
- `data/sedes_rn.csv` — coordenadas das 167 sedes municipais (origem e licença em `data/README.md`).

## Dados

| Arquivo | O que é | Como foi obtido |
| --- | --- | --- |
| `data/rn_municipios_ibge.json` | 167 municípios e as regiões geográficas imediatas | API de localidades do IBGE, em 03/12/2026 |
| `data/rn_malhas_municipios.json` | Polígonos municipais, qualidade intermediária | API de malhas do IBGE, em 03/12/2026 |

Os polígonos são do IBGE e os dados do OpenStreetMap usados no projeto seguem a licença ODbL.

## Membros

| Nome | Matrícula | Participação |
| --- | --- | --- |
| Felipe Rocha Silva | — | — |
| Kaiky Hanry Alencar Fernandes | — | — |
| Ankier Jose Barreira Lima | — | — |

## Declaração de uso de inteligência artificial

| Modelo | Etapa | Tipo de pedido | Revisão |
| --- | --- | --- | --- |
| Deepseek v4.1 Flash | Organização e documentação| Revisões organização de `src/` e dos notebooks, correção do rótulo do k-centro no notebook 03, unificação do carregador do PBF e testes de integridade | Leitura dos diffs e dos relatórios pelos membros |

Usos adicionais de IA pela equipe devem ser acrescentados à tabela antes da entrega, com modelo,
etapa, tipo de pedido e forma de revisão.
