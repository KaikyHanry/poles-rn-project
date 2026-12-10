# Polos regionais e rede de custo mínimo para os 167 municípios do RN

Projeto final de DCA3702 (Algoritmos e Estrutura de Dados II, UFRN).

**Tema:** polos regionais e rede de custo mínimo para os 167
municípios do Rio Grande do Norte.

**Link da página:** https://kaikyhanry.github.io/poles-rn-project/  
**Link do vídeo:**
- Parte 1: https://youtu.be/59FWMsc7VCA
- Parte 2: https://youtu.be/NiILdGKOpdc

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

Os números finais ficam nos notebooks e na página, na base com **sedes municipais**: árvore
geodésica de 2.277,6 km, árvore rodoviária de 2.918,6 km, união dos caminhos de 2.850,9 km e,
para k = 11 polos, IBGE com 5.624,9 km (raio 74,3 km), k-mediana com 5.096,6 km (raio 63,0 km)
e k-centro com 6.137,2 km (raio 66,1 km). A comparação com centroides permanece no notebook 01
e na página apenas como sensibilidade; ela não é a base dos resultados finais.

As figuras dos notebooks saem de `src/graficos.py`. Os JSON que a página lê são gravados em
`docs/data/`; entre eles, `tracados.json` é gerado pelo notebook 02 a partir de `src/rotas.py`
e guarda o traçado do menor caminho para todos os pares de sedes, usado na consulta livre.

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
| `data/sedes_rn.csv` | Latitude e longitude das 167 sedes municipais | Base comunitária `kelvins/municipios-brasileiros`, licença MIT; detalhes em `data/README.md` |
| `data/rn_municipios_ibge.json` | 167 municípios e as regiões geográficas imediatas | API de localidades do IBGE, em 03/12/2026 |
| `data/rn_malhas_municipios.json` | Polígonos municipais, qualidade intermediária | API de malhas do IBGE, em 03/12/2026 |
| `data/rn-latest.osm.pbf` | Malha viária do RN (cerca de 23 MB, não versionado) | OpenStreetMap (ODbL); baixado por `src/rede_viaria.py` se faltar |

Os polígonos são do IBGE, as sedes seguem a licença MIT (`data/LICENSE-sedes.txt`) e os dados do
OpenStreetMap usados no projeto seguem a licença ODbL.

## Membros

| Membro | Contribuições |
| --- | --- |
| Ankier Jose Barreira Lima | Pesquisa e estudo da aplicação do tema, busca pelos dados do IBGE e do OSM e notebook 01 |
| Kaiky Hanry Alencar Fernandes | Notebooks 01 e 02 e estruturação do repositório |
| Felipe Rocha Silva | Notebook 03, edição do vídeo, página e README |

## Declaração de uso de inteligência artificial

A equipe usou o modelo **DeepSeek v4.1 Flash 1017** (modelo de linguagem, em
interface de chat/assistente de código) como apoio ao trabalho, nas etapas abaixo. A IA
não substituiu a implementação nem a revisão: todo código, texto e número
entregue foi conferido pelos membros, reproduzido nos notebooks/testes quando
cabível.

| Etapa | Como a IA foi usada | Forma de revisão |
| --- | --- | --- |
| Estrutura do repositório | Sugestões de organização de pastas, separação entre código (`src/`), notebooks, dados (`data/`) e página publicada (`docs/`, raiz do GitHub Pages) | Leitura direta do que foi implementado, com alterações manuais quando necessário. |
| Discussão de ideias e modelagem | Brainstorm e comparação de alternativas: grafo completo das sedes × grafo viário completo, sede × centroide do polígono, linha reta × caminho pela malha | Debate entre os membros e conferência com o enunciado e os dados |
| Implementação e revisão de código | Apoio para escrever e revisar Kruskal, Prim, Dijkstra, A* e Dijkstra de múltiplas origens, além de scripts de exportação e da página estática | Testes (`pytest`), comparação com implementações de referência (NetworkX) e leitura do código |
| Depuração e conferência | Rodadas de revisão de código e de consistência teórica | Análise crítica do que a IA apontou como erro e/ou algo a ser incrementado/corrigido |
| Documentação | Apoio para redigir README | Leitura final pelos membros antes da entrega |
| Vídeo | Não foi utilizada na gravação nem na edição do vídeo

### Exemplos de pedidos típicos feitos à IA

- "Quero organizar a estrutura do repositório, código em `src/`, notebooks, dados
  e a página do GitHub Pages em `docs/`."
- "Faz sentido rodar Kruskal direto na malha viária, com 2,5 milhões de arcos e
  mão única, ou é melhor primeiro calcular os caminhos mínimos entre as sedes?"
- "Explique por que uma AGM não funciona em grafo dirigido e o que muda se eu
  usar o menor dos dois sentidos entre cada par de sedes."
- "Compare sede e centroide como ponto que representa o município: qual usar e
  como justificar essa decisão no trabalho?"
- "Ajude a implementar/revisar Dijkstra de múltiplas origens para ligar cada
  município ao polo mais próximo pela estrada."
- "Escreva um README direto e objetivo, com problema, resultados, código, dados,
  membros e declaração de IA, sem inventar o que cada integrante fez."
