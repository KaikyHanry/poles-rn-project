/* Página interativa do projeto de polos regionais — DCA3702/UFRN.
   Sem bibliotecas externas: SVG, fetch e JavaScript puro. */

const SVG_NS = "http://www.w3.org/2000/svg";
const $ = (seletor) => document.querySelector(seletor);
const $$ = (seletor) => Array.from(document.querySelectorAll(seletor));

const numero = new Intl.NumberFormat("pt-BR");
const decimal = new Intl.NumberFormat("pt-BR", {
  minimumFractionDigits: 1,
  maximumFractionDigits: 1,
});

const estado = {
  modo: "arvore",
  arvore: "geodesica",
  base: "sede",
  arestas: 166,
  extras: false,
  animando: false,
  polo: "ibge",
  k: 11,
  rotaTipo: "real",
  rotaIndice: 0,
};

let dados = null;
let projecao = null;
let tracados = null;
let tracadosPromessa = null;
let elementosArvore = [];
let temporizador = null;
let iniciado = false;

function svg(tag, atributos = {}) {
  const el = document.createElementNS(SVG_NS, tag);
  for (const [chave, valor] of Object.entries(atributos)) {
    el.setAttribute(chave, valor);
  }
  return el;
}

function km(valor) {
  return `${decimal.format(valor)} km`;
}

function definirStats(principal, secundario, terciario) {
  const itens = { principal, secundario, terciario };
  for (const [nome, item] of Object.entries(itens)) {
    $(`#rotulo-${nome}`).textContent = item.rotulo;
    $(`#valor-${nome}`).textContent = item.valor;
    $(`#detalhe-${nome}`).textContent = item.detalhe || "";
  }
}

function limparCamadas() {
  ["g-arvore", "g-extras", "g-polos", "g-rota"].forEach((id) => {
    const grupo = document.getElementById(id);
    if (grupo) grupo.replaceChildren();
  });
  elementosArvore = [];
}

function pararAnimacao() {
  if (temporizador) {
    clearInterval(temporizador);
    temporizador = null;
  }
  estado.animando = false;
  const botao = $("#arvore-play");
  if (botao) botao.textContent = "▶ Construir";
}

/* ---------------------------------------------------------------- projeção */

function percorrerCoordenadas(geometria, callback) {
  if (!geometria) return;
  if (geometria.type === "Polygon") {
    for (const anel of geometria.coordinates) {
      for (const ponto of anel) callback(ponto);
    }
  } else if (geometria.type === "MultiPolygon") {
    for (const poligono of geometria.coordinates) {
      for (const anel of poligono) {
        for (const ponto of anel) callback(ponto);
      }
    }
  }
}

function computarProjecao(sedes, malhas) {
  let lonMin = Infinity;
  let lonMax = -Infinity;
  let latMin = Infinity;
  let latMax = -Infinity;

  const visitar = ([lon, lat]) => {
    lonMin = Math.min(lonMin, lon);
    lonMax = Math.max(lonMax, lon);
    latMin = Math.min(latMin, lat);
    latMax = Math.max(latMax, lat);
  };

  sedes.forEach((s) => visitar([s.lon, s.lat]));
  malhas.features.forEach((f) => percorrerCoordenadas(f.geometry, visitar));

  const largura = 1000;
  const altura = 620;
  const margem = 26;
  const cosseno = Math.cos((((latMin + latMax) / 2) * Math.PI) / 180);
  const escala = Math.min(
    (largura - 2 * margem) / ((lonMax - lonMin) * cosseno),
    (altura - 2 * margem) / (latMax - latMin)
  );
  const deslocamentoX = (largura - (lonMax - lonMin) * cosseno * escala) / 2;
  const deslocamentoY = (altura - (latMax - latMin) * escala) / 2;

  return {
    largura,
    altura,
    x: (lon) => deslocamentoX + (lon - lonMin) * cosseno * escala,
    y: (lat) => deslocamentoY + (latMax - lat) * escala,
  };
}

function caminhoDeGeometria(geometria) {
  let d = "";
  const anel = (coordenadas) => {
    coordenadas.forEach(([lon, lat], indice) => {
      d += `${indice === 0 ? "M" : "L"}${projecao.x(lon).toFixed(2)},${projecao.y(lat).toFixed(2)}`;
    });
    d += "Z";
  };

  if (geometria.type === "Polygon") {
    geometria.coordinates.forEach(anel);
  } else if (geometria.type === "MultiPolygon") {
    geometria.coordinates.forEach((poligono) => poligono.forEach(anel));
  }
  return d;
}

function caminhoDeLinha(linha) {
  return linha
    .map(([lon, lat], indice) => {
      const x = projecao.x(lon).toFixed(2);
      const y = projecao.y(lat).toFixed(2);
      return `${indice === 0 ? "M" : "L"}${x},${y}`;
    })
    .join(" ");
}

/* ---------------------------------------------------------------- mapa base */

function desenharMapaBase() {
  const svgMapa = $("#mapa");
  const grupos = [
    ["g-contornos", "contornos"],
    ["g-arvore", "árvore"],
    ["g-extras", "extras"],
    ["g-polos", "polos"],
    ["g-rota", "rotas"],
    ["g-sedes", "sedes"],
  ];
  grupos.forEach(([id]) => {
    const g = svg("g", { id });
    svgMapa.appendChild(g);
  });

  const gContornos = document.getElementById("g-contornos");
  for (const feature of dados.malhas.features) {
    const d = caminhoDeGeometria(feature.geometry);
    if (!d) continue;
    const caminho = svg("path", { d, class: "contorno" });
    const nome = feature.properties && feature.properties.codarea
      ? (dados.sedes.find((s) => s.codigo === feature.properties.codarea) || {}).nome
      : null;
    if (nome) {
      const titulo = svg("title");
      titulo.textContent = nome;
      caminho.appendChild(titulo);
    }
    gContornos.appendChild(caminho);
  }

  const gSedas = document.getElementById("g-sedes");
  dados.sedes.forEach((sede, indice) => {
    const circulo = svg("circle", {
      cx: projecao.x(sede.lon),
      cy: projecao.y(sede.lat),
      r: 3.1,
      class: "sede",
      "data-indice": indice,
    });
    const titulo = svg("title");
    titulo.textContent = `${sede.nome} — ${sede.regiao}`;
    circulo.appendChild(titulo);
    instalarTooltip(circulo, `${sede.nome} · ${sede.regiao}`);
    gSedas.appendChild(circulo);
  });
}

function instalarTooltip(elemento, texto) {
  const tooltip = $("#tooltip");
  const area = $(".mapa-area");

  const posicionar = (evento) => {
    const retangulo = area.getBoundingClientRect();
    tooltip.style.left = `${evento.clientX - retangulo.left}px`;
    tooltip.style.top = `${evento.clientY - retangulo.top}px`;
  };

  elemento.addEventListener("mouseenter", (evento) => {
    tooltip.textContent = texto;
    tooltip.hidden = false;
    posicionar(evento);
  });
  elemento.addEventListener("mousemove", posicionar);
  elemento.addEventListener("mouseleave", () => {
    tooltip.hidden = true;
  });
}

/* ---------------------------------------------------------------- árvore */

function pontoDoMunicipio(indice, base = estado.base) {
  const sede = dados.sedes[indice];
  if (base === "centroide" && sede.centroide) {
    return { lon: sede.centroide[0], lat: sede.centroide[1] };
  }
  return sede;
}

/* Na base de centroides os pontos do mapa saem da sede para o baricentro. */
function posicionarPontos() {
  const base = estado.modo === "arvore" ? estado.base : "sede";
  const grupo = document.getElementById("g-sedes");
  if (grupo) {
    Array.from(grupo.children).forEach((circulo, indice) => {
      const ponto = pontoDoMunicipio(indice, base);
      circulo.setAttribute("cx", projecao.x(ponto.lon));
      circulo.setAttribute("cy", projecao.y(ponto.lat));
    });
  }
  const legenda = document.getElementById("legenda-ponto");
  if (legenda) {
    legenda.lastChild.textContent = base === "centroide" ? " centroide" : " sede";
  }
}

function arestasDaArvore() {
  if (estado.arvore === "rodoviaria") return dados.rod.agm;
  return estado.base === "centroide" ? dados.agm.arestas_centroide : dados.agm.arestas;
}

function arestasComuns() {
  if (arestasComuns.cache === undefined) {
    const chave = (e) => (e[0] < e[1] ? `${e[0]}-${e[1]}` : `${e[1]}-${e[0]}`);
    const sedes = new Set(dados.agm.arestas.map(chave));
    arestasComuns.cache = dados.agm.arestas_centroide.filter((e) => sedes.has(chave(e))).length;
  }
  return arestasComuns.cache;
}

function desenharExtras() {
  const grupo = document.getElementById("g-extras");
  grupo.replaceChildren();
  if (!estado.extras || estado.arvore !== "geodesica" || estado.base !== "sede") return;

  dados.agm.extras.forEach(([u, v]) => {
    const a = dados.sedes[u];
    const b = dados.sedes[v];
    grupo.appendChild(svg("line", {
      x1: projecao.x(a.lon),
      y1: projecao.y(a.lat),
      x2: projecao.x(b.lon),
      y2: projecao.y(b.lat),
      class: "aresta extra",
    }));
  });
}

function atualizarArvore() {
  const arestas = arestasDaArvore();
  const total = arestas.slice(0, estado.arestas).reduce((soma, aresta) => {
    return soma + (estado.arvore === "geodesica" ? aresta[2] : aresta.km);
  }, 0);

  elementosArvore.forEach((elemento, indice) => {
    elemento.style.display = indice < estado.arestas ? "" : "none";
  });

  $("#arvore-slider").value = estado.arestas;
  $("#arvore-contagem").textContent = estado.arestas;

  if (estado.arvore === "geodesica") {
    const extras = dados.agm.extras.length;
    const terceiro = estado.base === "centroide"
      ? { rotulo: "Em comum", valor: `${arestasComuns()}/166`, detalhe: "mesmas ligações das sedes" }
      : { rotulo: "Extras", valor: `${estado.extras ? extras : 0}/${extras}`, detalhe: "ligações opcionais" };
    definirStats(
      { rotulo: "Comprimento", valor: km(total), detalhe: `${estado.arestas} de 166 arestas` },
      { rotulo: "Arestas", valor: `${estado.arestas}/166`,
        detalhe: estado.base === "centroide" ? "centroides" : "sedes" },
      terceiro
    );
  } else {
    const serie = dados.rod.uniao_por_aresta;
    const uniao = !serie ? dados.rod.uniao_km
      : estado.arestas === 0 ? 0 : serie[estado.arestas - 1];
    const economia = total > 0 ? Math.max(0, (1 - uniao / total) * 100) : 0;
    definirStats(
      { rotulo: "Comprimento", valor: km(total), detalhe: `${estado.arestas} de 166 arestas` },
      { rotulo: "Arestas", valor: `${estado.arestas}/166`, detalhe: "caminhos reais" },
      { rotulo: "União", valor: km(uniao), detalhe: `${decimal.format(economia)}% menos que a soma` }
    );
  }

  if (estado.arvore !== "geodesica") {
    $("#arvore-explicacao").textContent = "A árvore rodoviária usa os caminhos reais sobre a malha do OpenStreetMap. A soma das 166 ligações é 2.918,6 km; a união dos trechos compartilhados cai para 2.850,9 km.";
  } else if (estado.base === "centroide") {
    $("#arvore-explicacao").textContent = "Aqui cada município é o baricentro do seu polígono, e os pontos e as ligações são desenhados nessa posição. A árvore fica em 2.365,9 km, 88,3 km mais longa que a das sedes, e 52 das 166 ligações mudam de par.";
  } else {
    $("#arvore-explicacao").textContent = "A árvore geodésica liga as sedes pela menor distância em linha reta. Cada aresta aceita é a mais barata que não fecha ciclo; o resultado tem 2.277,6 km.";
  }
}

function renderArvore() {
  const arestas = arestasDaArvore();
  const grupo = document.getElementById("g-arvore");
  elementosArvore = [];

  arestas.forEach((aresta, indice) => {
    let elemento;
    if (estado.arvore === "geodesica") {
      const [u, v] = aresta;
      const a = pontoDoMunicipio(u);
      const b = pontoDoMunicipio(v);
      elemento = svg("line", {
        x1: projecao.x(a.lon),
        y1: projecao.y(a.lat),
        x2: projecao.x(b.lon),
        y2: projecao.y(b.lat),
        class: "aresta",
      });
    } else {
      elemento = svg("path", {
        d: caminhoDeLinha(aresta.linha),
        class: "aresta rodovia",
      });
    }
    grupo.appendChild(elemento);
    elementosArvore.push(elemento);
  });

  $("#arvore-slider").max = String(arestas.length);
  if (estado.arestas > arestas.length) estado.arestas = arestas.length;
  $("#arvore-slider").value = estado.arestas;
  $("#arvore-extras").disabled = estado.arvore !== "geodesica" || estado.base !== "sede";
  $("#arvore-base").hidden = estado.arvore !== "geodesica";
  desenharExtras();
  atualizarArvore();
}

/* ---------------------------------------------------------------- polos */

function cenarioAtual() {
  if (estado.polo === "ibge") return dados.polos.ibge;
  const lista = estado.polo === "mediana" ? dados.polos.k_mediana : dados.polos.k_centro;
  return lista[Math.max(0, Math.min(29, estado.k - 1))];
}

function desenharPolos() {
  const grupo = document.getElementById("g-polos");
  grupo.replaceChildren();
  const cenario = cenarioAtual();

  cenario.atribuicao.forEach((polo, indice) => {
    if (polo === indice) return;
    const a = dados.sedes[indice];
    const b = dados.sedes[polo];
    grupo.appendChild(svg("line", {
      x1: projecao.x(a.lon),
      y1: projecao.y(a.lat),
      x2: projecao.x(b.lon),
      y2: projecao.y(b.lat),
      class: "aresta polo",
    }));
  });

  cenario.arestas_espinha.forEach(([u, v]) => {
    const a = dados.sedes[u];
    const b = dados.sedes[v];
    grupo.appendChild(svg("line", {
      x1: projecao.x(a.lon),
      y1: projecao.y(a.lat),
      x2: projecao.x(b.lon),
      y2: projecao.y(b.lat),
      class: "aresta espinha",
    }));
  });

  cenario.polos.forEach((indice, posicao) => {
    const sede = dados.sedes[indice];
    const x = projecao.x(sede.lon);
    const y = projecao.y(sede.lat);
    grupo.appendChild(svg("circle", { cx: x, cy: y, r: 5.2, class: "polo-ponto" }));
    const texto = svg("text", { x, y: y - 8, class: "polo-texto" });
    texto.textContent = String(posicao + 1);
    grupo.appendChild(texto);
  });

  definirStats(
    { rotulo: "Custo", valor: km(cenario.total), detalhe: `raio de ${km(cenario.raio)}` },
    { rotulo: "Estrelas", valor: km(cenario.estrelas), detalhe: "ligações aos polos" },
    { rotulo: "Espinha", valor: km(cenario.espinha), detalhe: `${cenario.polos.length} polos` }
  );

  const nomes = { ibge: "IBGE", mediana: "k-mediana", centro: "k-centro" };
  $("#polos-explicacao").textContent = estado.polo === "ibge"
    ? "O IBGE usa as 11 regiões imediatas: cada município se liga ao polo mais próximo e os polos se conectam por uma árvore mínima. O custo é a soma das ligações mais a espinha."
    : `O ${nomes[estado.polo]} é um guloso: escolhe os polos um a um segundo o próprio critério. O resultado depende do ponto de partida e não garante o ótimo.`;

  const variacao = dados.polos.k_centro_variacao;
  const nota = $("#polos-variacao");
  if (variacao && estado.polo === "centro" && estado.k === 11) {
    nota.hidden = false;
    nota.textContent = `Com 11 polos, o k-centro custa entre ${km(variacao.total[0])} e ${km(variacao.total[1])}, `
      + `e o raio fica entre ${km(variacao.raio[0])} e ${km(variacao.raio[1])}, conforme o município escolhido para começar.`;
  } else {
    nota.hidden = true;
  }

  desenharTabelaPolos();
}

function desenharTabelaPolos() {
  const linhas = [
    ["IBGE (11)", dados.polos.ibge, estado.polo === "ibge"],
    [`k-mediana (k=${estado.k})`, dados.polos.k_mediana[estado.k - 1], estado.polo === "mediana"],
    [`k-centro (k=${estado.k})`, dados.polos.k_centro[estado.k - 1], estado.polo === "centro"],
  ];
  $("#polos-tabela").innerHTML = linhas
    .map(([nome, cenario, atual]) => {
      return `<div class="linha-tabela ${atual ? "atual" : ""}">
        <span>${nome}</span>
        <b>${km(cenario.total)} · raio ${km(cenario.raio)}</b>
      </div>`;
    })
    .join("");
}

/* ---------------------------------------------------------------- rotas */

function marcador(indice, classe) {
  if (indice < 0 || !dados.sedes[indice]) return;
  const sede = dados.sedes[indice];
  const grupo = document.getElementById("g-rota");
  grupo.appendChild(svg("circle", {
    cx: projecao.x(sede.lon),
    cy: projecao.y(sede.lat),
    r: 5,
    class: `marcador ${classe}`,
  }));
  const texto = svg("text", {
    x: projecao.x(sede.lon),
    y: projecao.y(sede.lat) - 9,
    class: "rotulo-rota",
  });
  texto.textContent = sede.nome;
  grupo.appendChild(texto);
}

function desenharRotaReal(indice) {
  const rota = dados.rotas[indice];
  if (!rota) return;
  estado.rotaTipo = "real";
  estado.rotaIndice = indice;
  limparCamadas();

  const grupo = document.getElementById("g-rota");
  grupo.appendChild(svg("path", {
    d: caminhoDeLinha(rota.linha),
    class: "aresta rota-real",
  }));
  const indiceOrigem = dados.sedes.findIndex((s) => s.nome === rota.origem);
  const indiceDestino = dados.sedes.findIndex((s) => s.nome === rota.destino);
  marcador(indiceOrigem, "");
  marcador(indiceDestino, "destino");

  definirStats(
    { rotulo: "Distância", valor: km(rota.km), detalhe: `linha reta: ${km(rota.reta_km)}` },
    { rotulo: "Dijkstra", valor: numero.format(rota.dijkstra), detalhe: "nós visitados" },
    {
      rotulo: "A*",
      valor: numero.format(rota.a_estrela),
      detalhe: `${(rota.dijkstra / rota.a_estrela).toFixed(1)}× menos nós`,
    }
  );
  $("#rota-explicacao").textContent = `Traçado real da malha viária para ${rota.rota}. O A* devolve a mesma distância do Dijkstra visitando menos nós.`;
}

function desenharRotaMatriz() {
  const origem = Number($("#origem").value);
  const destino = Number($("#destino").value);
  estado.rotaTipo = "matriz";

  if (origem === destino) {
    limparCamadas();
    marcador(origem, "");
    definirStats(
      { rotulo: "Distância", valor: "0,0 km", detalhe: "mesma sede" },
      { rotulo: "Rota", valor: "1 sede", detalhe: "origem = destino" },
      { rotulo: "Traçado", valor: "entre sedes", detalhe: "sem geometria de vias" }
    );
    $("#rota-explicacao").textContent = "Escolha dois municípios diferentes para consultar uma rota.";
    return;
  }

  const nomeOrigem = dados.sedes[origem].nome;
  const nomeDestino = dados.sedes[destino].nome;
  const curada = dados.rotas.findIndex(
    (rota) => rota.origem === nomeOrigem && rota.destino === nomeDestino
  );
  if (curada >= 0) {
    desenharRotaReal(curada);
    return;
  }

  consultarRotaDaMatriz(origem, destino);
}

/* Traçados de todos os pares, buscados só na primeira consulta livre:
   o arquivo é grande e não faz parte da carga inicial da página. */
function indiceDoPar(i, j) {
  const a = Math.min(i, j);
  const b = Math.max(i, j);
  const n = dados.sedes.length;
  return (a * (2 * n - 1 - a)) / 2 + (b - a - 1);
}

function decodificarLinha(linha, escala) {
  const pontos = [];
  let x = 0;
  let y = 0;
  linha.forEach(([dx, dy], indice) => {
    x = indice === 0 ? dx : x + dx;
    y = indice === 0 ? dy : y + dy;
    pontos.push([x / escala, y / escala]);
  });
  return pontos;
}

async function carregarTracados() {
  if (tracados) return tracados;
  if (!tracadosPromessa) {
    tracadosPromessa = fetch("data/tracados.json")
      .then((resposta) => (resposta.ok ? resposta.json() : null))
      .catch(() => null);
  }
  tracados = await tracadosPromessa;
  return tracados;
}

async function consultarRotaDaMatriz(origem, destino) {
  const nomeOrigem = dados.sedes[origem].nome;
  const nomeDestino = dados.sedes[destino].nome;
  const geometrias = await carregarTracados();
  if (estado.modo !== "rota" || estado.rotaTipo !== "matriz") return; // trocou de aba durante a espera

  const distancia = dados.rod.matriz_km[origem][destino];
  const linha = geometrias && geometrias.linhas[indiceDoPar(origem, destino)];
  limparCamadas();

  const a = dados.sedes[origem];
  const b = dados.sedes[destino];
  const grupo = document.getElementById("g-rota");
  if (linha) {
    grupo.appendChild(svg("path", {
      d: caminhoDeLinha(decodificarLinha(linha, geometrias.escala)),
      class: "aresta rota-vias",
    }));
  } else {
    grupo.appendChild(svg("line", {
      x1: projecao.x(a.lon), y1: projecao.y(a.lat),
      x2: projecao.x(b.lon), y2: projecao.y(b.lat),
      class: "aresta rota-matriz",
    }));
  }
  marcador(origem, "");
  marcador(destino, "destino");

  definirStats(
    { rotulo: "Distância", valor: km(distancia), detalhe: "matriz rodoviária" },
    { rotulo: "Par", valor: `${nomeOrigem} → ${nomeDestino}`, detalhe: "menor caminho" },
    linha
      ? { rotulo: "Traçado", valor: "pelas vias", detalhe: "nós do OpenStreetMap" }
      : { rotulo: "Traçado", valor: "sem vias", detalhe: "traçado indisponível" }
  );
  $("#rota-explicacao").textContent = linha
    ? `O traçado segue as ruas do menor caminho entre ${nomeOrigem} e ${nomeDestino}, no sentido mais barato; a distância é a da matriz rodoviária 167 × 167.`
    : `O traçado de ${nomeOrigem}–${nomeDestino} não pôde ser carregado; a distância ${km(distancia)} vem da matriz rodoviária 167 × 167.`;
}

/* ---------------------------------------------------------------- modos */

const titulos = {
  arvore: ["Árvore geradora mínima", "As 167 sedes e a rede de menor comprimento"],
  polos: ["Polos regionais", "Partição do estado e custo da rede em dois níveis"],
  rota: ["Rota entre municípios", "Dijkstra, A* e caminhos reais sobre a malha"],
  sobre: ["Sobre o projeto", "Modelo, dados e algoritmos"],
};

function mostrarPainel() {
  const mapa = { arvore: "#painel-arvore", polos: "#painel-polos", rota: "#painel-rota", sobre: "#painel-sobre" };
  Object.entries(mapa).forEach(([modo, seletor]) => {
    $(seletor).hidden = modo !== estado.modo;
  });
  $$(".aba").forEach((botao) => {
    botao.classList.toggle("ativa", botao.dataset.modo === estado.modo);
  });
  const [titulo, subtitulo] = titulos[estado.modo];
  $("#mapa-titulo").textContent = titulo;
  $("#mapa-subtitulo").textContent = subtitulo;
}

function render() {
  pararAnimacao();
  limparCamadas();
  mostrarPainel();
  posicionarPontos();

  if (estado.modo === "arvore") {
    renderArvore();
  } else if (estado.modo === "polos") {
    desenharPolos();
  } else if (estado.modo === "rota") {
    if (estado.rotaTipo === "real") {
      desenharRotaReal(estado.rotaIndice);
    } else {
      desenharRotaMatriz();
    }
  } else {
    definirStats(
      { rotulo: "Municípios", valor: "167", detalhe: "13.861 pares" },
      { rotulo: "Geodésica", valor: km(2277.6), detalhe: "2.365,9 km com centroides" },
      { rotulo: "Rodoviária", valor: km(2918.6), detalhe: "união de 2.850,9 km" }
    );
  }
}

function configurarEventos() {
  $$(".aba").forEach((botao) => {
    botao.addEventListener("click", () => {
      estado.modo = botao.dataset.modo;
      render();
    });
  });

  $$("[data-arvore]").forEach((botao) => {
    botao.addEventListener("click", () => {
      estado.arvore = botao.dataset.arvore;
      estado.arestas = 166;
      if (estado.arvore !== "geodesica") {
        estado.base = "sede";
        $$("[data-base]").forEach((b) => b.classList.toggle("ativa", b.dataset.base === "sede"));
      }
      $$("[data-arvore]").forEach((b) => b.classList.toggle("ativa", b === botao));
      render();
    });
  });

  $$("[data-base]").forEach((botao) => {
    botao.addEventListener("click", () => {
      estado.base = botao.dataset.base;
      estado.arestas = 166;
      if (estado.base === "centroide") {
        estado.extras = false;
        $("#arvore-extras").checked = false;
      }
      $$("[data-base]").forEach((b) => b.classList.toggle("ativa", b === botao));
      render();
    });
  });

  $("#arvore-slider").addEventListener("input", (evento) => {
    pararAnimacao();
    estado.arestas = Number(evento.target.value);
    atualizarArvore();
  });

  $("#arvore-extras").addEventListener("change", (evento) => {
    estado.extras = evento.target.checked;
    desenharExtras();
    atualizarArvore();
  });

  $("#arvore-play").addEventListener("click", () => {
    if (estado.animando) {
      pararAnimacao();
      return;
    }
    estado.animando = true;
    estado.arestas = 0;
    $("#arvore-play").textContent = "⏸ Pausar";
    atualizarArvore();
    temporizador = setInterval(() => {
      estado.arestas = Math.min(166, estado.arestas + 2);
      atualizarArvore();
      if (estado.arestas >= 166) pararAnimacao();
    }, 55);
  });

  $("#arvore-reset").addEventListener("click", () => {
    pararAnimacao();
    estado.arestas = 0;
    estado.extras = false;
    $("#arvore-extras").checked = false;
    desenharExtras();
    atualizarArvore();
  });

  $$("[data-polo]").forEach((botao) => {
    botao.addEventListener("click", () => {
      estado.polo = botao.dataset.polo;
      $$("[data-polo]").forEach((b) => b.classList.toggle("ativa", b === botao));
      const controle = $("#polos-slider");
      if (estado.polo === "ibge") {
        estado.k = 11;
        controle.value = "11";
        controle.disabled = true;
      } else {
        controle.disabled = false;
      }
      $("#polos-k").textContent = estado.polo === "ibge" ? "11 (fixo)" : String(estado.k);
      render();
    });
  });

  $("#polos-slider").addEventListener("input", (evento) => {
    estado.k = Number(evento.target.value);
    $("#polos-k").textContent = String(estado.k);
    desenharPolos();
  });

  $("#rota-real").addEventListener("change", (evento) => {
    desenharRotaReal(Number(evento.target.value));
  });

  $("#rota-real-btn").addEventListener("click", () => {
    desenharRotaReal(Number($("#rota-real").value));
  });

  $("#rota-matriz-btn").addEventListener("click", desenharRotaMatriz);
}

/* ---------------------------------------------------------------- carga */

async function carregarDados() {
  const arquivos = {
    sedes: "data/sedes.json",
    agm: "data/agm_geodesica.json",
    polos: "data/polos.json",
    rod: "data/rodoviario.json",
    rotas: "data/rotas.json",
    malhas: "data/rn_malhas_municipios.json",
  };
  const respostas = await Promise.all(
    Object.entries(arquivos).map(async ([chave, caminho]) => {
      const resposta = await fetch(caminho);
      if (!resposta.ok) throw new Error(`Falha ao carregar ${caminho}: ${resposta.status}`);
      return [chave, await resposta.json()];
    })
  );
  dados = Object.fromEntries(respostas);
}

function preencherSeletores() {
  const rotas = $("#rota-real");
  dados.rotas.forEach((rota, indice) => {
    const opcao = document.createElement("option");
    opcao.value = String(indice);
    opcao.textContent = `${rota.rota} (${km(rota.km)})`;
    rotas.appendChild(opcao);
  });
  rotas.value = "1"; // Natal–Mossoró como rota inicial
  estado.rotaIndice = 1;

  const ordenados = dados.sedes
    .map((sede, indice) => ({ nome: sede.nome, indice }))
    .sort((a, b) => a.nome.localeCompare(b.nome, "pt-BR"));

  ["origem", "destino"].forEach((id) => {
    const select = $(`#${id}`);
    ordenados.forEach(({ nome, indice }) => {
      const opcao = document.createElement("option");
      opcao.value = String(indice);
      opcao.textContent = nome;
      select.appendChild(opcao);
    });
  });

  const achar = (nome) => dados.sedes.findIndex((s) => s.nome === nome);
  $("#origem").value = String(achar("Natal"));
  $("#destino").value = String(achar("Mossoró"));
}

async function iniciar() {
  if (iniciado) return;
  iniciado = true;
  try {
    await carregarDados();
    projecao = computarProjecao(dados.sedes, dados.malhas);
    desenharMapaBase();
    preencherSeletores();
    configurarEventos();
    $("#nota-status").textContent = "Dados carregados · escolha uma aba e interaja com o mapa.";
    render();
  } catch (erro) {
    console.error(erro);
    $("#nota-status").textContent = `Erro ao carregar os dados: ${erro.message}`;
  }
}

document.addEventListener("DOMContentLoaded", iniciar);
