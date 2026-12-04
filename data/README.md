# Dados

| Arquivo | O que é | Origem |
| --- | --- | --- |
| `sedes_rn.csv` | Latitude e longitude das 167 sedes municipais do RN | [kelvins/municipios-brasileiros](https://github.com/kelvins/municipios-brasileiros), commit `503e2f7`, arquivo `csv/municipios.csv`, filtrado por `codigo_uf = 24` |

A base é comunitária e não é uma publicação oficial do IBGE. A licença é MIT (texto em `LICENSE-sedes.txt`).

O extrato `rn-latest.osm.pbf` não é versionado. Ele é baixado por `src/rede_viaria.py` e usa dados do OpenStreetMap, sob licença ODbL.
