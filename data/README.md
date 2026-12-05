# Dados

| Arquivo | O que é | Origem |
| --- | --- | --- |
| `sedes_rn.csv` | Latitude e longitude das 167 sedes municipais do RN | [kelvins/municipios-brasileiros](https://github.com/kelvins/municipios-brasileiros), commit `503e2f7`, arquivo `csv/municipios.csv`, filtrado por `codigo_uf = 24` |
| `rn_municipios_ibge.json` | Os 167 municípios e as regiões geográficas imediatas | API de localidades do IBGE, baixada em 03/12/2026 |
| `rn_malhas_municipios.json` | Polígonos municipais, qualidade intermediária | API de malhas do IBGE, baixada em 03/12/2026 |

A base é comunitária e não é uma publicação oficial do IBGE. A licença é MIT (texto em `LICENSE-sedes.txt`).

O extrato `rn-latest.osm.pbf` não é versionado. Ele é baixado por `src/rede_viaria.py` e usa dados do OpenStreetMap, sob licença ODbL.

Os dois JSON do IBGE são a entrada de `src/municipios.py`; `garantir_dados()` os baixa de novo se
faltarem. O que a página publica é uma cópia em `docs/data/`, não o arquivo desta pasta.
