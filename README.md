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

## Documento de decisão

`doc/projeto.pdf` registra o tema, os números da linha de base e as sete escolhas que faltam fechar,
entre elas o peso da aresta, o ponto que representa cada município e a definição de polo. O fonte
LaTeX fica em `doc/projeto.tex`, com a figura em `doc/mapa_rn.tex`, mas o PDF é a versão publicada.

A figura do mapa é gerada por `doc/gerar_figura.py` a partir das APIs do IBGE. O script precisa de
`requests`, `shapely` e `networkx`; os JSON do IBGE ficam em cache em `doc/dados/` e não são baixados
de novo. A figura rodoviária é gerada por `doc/gerar_mapa_rodoviario.py`, que lê o PBF do estado e
recalcula a matriz com Dijkstra; precisa de `pyrosm`, `scipy` e `shapely`.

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
