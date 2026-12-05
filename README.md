# Polos regionais e rede de custo mínimo para os 167 municípios do RN

Projeto final de DCA3702 (Algoritmos e Estrutura de Dados II, UFRN).

**Tema:** polos regionais e rede de custo mínimo para os 167
municípios do Rio Grande do Norte. O tema pode ser ajustado depois da discussão registrada em
[`doc/projeto.pdf`](doc/projeto.pdf).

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

## Documentos

`doc/projeto.pdf` registra o tema, os números da linha de base (centroides) e as sete decisões
fechadas em 03/12/2026. O fonte LaTeX fica em `doc/projeto.tex`, com as figuras em
`doc/mapa_rn.tex` e `doc/mapa_rn_rodoviario.tex`; o PDF é a versão publicada e fica congelado.

`doc/resultados.pdf` é a versão final, na base com **sedes municipais**: árvore geodésica de
2.277,6 km, árvore rodoviária de 2.918,6 km e os cenários de polo. O fonte fica em
`doc/resultados.tex`, com as figuras `doc/mapa_rn_sede.tex` e `doc/mapa_rn_rodoviario_sede.tex`.

As figuras são geradas por `scripts/gerar_mapas.py`, que substitui os dois scripts antigos de
`doc/`. Com `--base sede` ele grava as figuras finais; com `--base centroide` reproduz os números da
linha de base (o desenho rodoviário pode escolher outro caminho de mesmo custo). O script lê o PBF
do estado com `pyrosm` e usa `scipy` para a matriz rodoviária.

## Código e notebooks

- `src/` — algoritmos próprios (`algoritmos.py`: Kruskal, Prim, Dijkstra, A*, Dijkstra de múltiplas
  origens), carga dos municípios (`municipios.py`), malha viária do PBF (`rede_viaria.py`), polos e
  custo da rede (`polos.py`), figuras (`graficos.py`) e bootstrap dos notebooks (`notebook.py`).
- `notebooks/` — 01 árvore geradora mínima, 02 Dijkstra e A* na malha viária, 03 polos regionais.
  Rodam no Colab ou localmente; as dependências estão em `requirements.txt`.
- `scripts/` — `gerar_mapas.py`, gerador único das figuras TikZ.
- `tests/` — `python -m pytest tests` confere os algoritmos contra o NetworkX, o bootstrap dos
  notebooks e a integridade dos JSON publicados em `docs/data/`.
- `data/sedes_rn.csv` — coordenadas das 167 sedes municipais (origem e licença em `data/README.md`).

## Dados

| Arquivo | O que é | Como foi obtido |
| --- | --- | --- |
| `doc/dados/rn_municipios_ibge.json` | 167 municípios e as regiões geográficas imediatas | API de localidades do IBGE, em 03/12/2026 |
| `doc/dados/rn_malhas_municipios.json` | Polígonos municipais, qualidade intermediária | API de malhas do IBGE, em 03/12/2026 |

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
| GLM (via OpenCode) | Organização e relatórios | Análise de redundâncias entre as branches (relatórios em PDF), organização de `src/` e dos notebooks, correção do rótulo do k-centro no notebook 03, unificação do carregador do PBF e testes de integridade | Leitura dos diffs e dos relatórios pelos membros |

Usos adicionais de IA pela equipe devem ser acrescentados à tabela antes da entrega, com modelo,
etapa, tipo de pedido e forma de revisão.
