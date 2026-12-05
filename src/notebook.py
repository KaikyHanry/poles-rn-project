"""Bootstrap comum dos notebooks: raiz do repositório, pasta de saída e gravação.

Os notebooks precisam funcionar tanto na raiz do repositório quanto no Colab, onde
o clone é feito na primeira célula. Este módulo concentra essa lógica para que os
três notebooks não repitam o mesmo bloco de 20 linhas.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

REPOSITORIO = "https://github.com/KaikyHanry/poles-rn-project"


def achar_raiz(inicio: Path | None = None) -> Path | None:
    """Sobe a partir de `inicio` até achar a raiz que contém src/algoritmos.py."""
    inicio = Path(inicio or Path.cwd()).resolve()
    candidatos = [inicio, *inicio.parents, inicio / "poles-rn-project"]
    for pasta in candidatos:
        if (pasta / "src" / "algoritmos.py").is_file():
            return pasta
    return None


def preparar(inicio: Path | None = None, clonar: bool = True) -> tuple[Path, Path]:
    """Devolve (raiz, pasta de saída), clonando o repositório se preciso for."""
    raiz = achar_raiz(inicio)
    if raiz is None and clonar:
        subprocess.run(["git", "clone", "--depth", "1", REPOSITORIO], check=True)
        raiz = achar_raiz(inicio)
    if raiz is None:
        raise RuntimeError("src/algoritmos.py não encontrado; clone o repositório antes de rodar.")
    if str(raiz) not in sys.path:
        sys.path.insert(0, str(raiz))
    saida = raiz / "docs" / "data"
    saida.mkdir(parents=True, exist_ok=True)
    return raiz, saida


def gravar(saida: Path, nome: str, dados) -> None:
    """Grava um JSON compacto em docs/data/ e informa o tamanho."""
    caminho = Path(saida) / nome
    caminho.write_text(
        json.dumps(dados, ensure_ascii=False, separators=(",", ":")),
        encoding="utf-8",
    )
    print(f"{caminho.relative_to(caminho.parents[2])}  {caminho.stat().st_size / 1024:.1f} kB")
