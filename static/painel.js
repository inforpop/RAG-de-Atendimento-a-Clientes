"use strict";
const $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)];
const esc = t => String(t ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const num = (v, d = 0) => Number(v ?? 0).toLocaleString("pt-BR", { minimumFractionDigits: d, maximumFractionDigits: d });
const pct = (v, d = 0) => num(v * 100, d) + "%";
const reais = v => Number(v ?? 0).toLocaleString("pt-BR", { style: "currency", currency: "BRL", maximumFractionDigits: 0 });
const data = d => d.slice(0, 10).split("-").reverse().join("/");
const MESES = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"];
const EXEMPLOS = [
  ["Atraso", `Meu pedido ${document.body.dataset.atraso} está atrasado e o rastreio não atualiza.`],
  ["Defeito", "O notebook chegou e não liga. O que eu faço?"],
  ["Reembolso", "Paguei com Pix. Em quantos dias cai o reembolso?"],
  ["Troca", "O tênis ficou apertado, quero trocar por outro tamanho."],
  ["Devolução", "Me arrependi da compra, posso devolver o produto?"],
  ["Produto errado", "Recebi um produto errado, comprei preto e veio branco."],
  ["Cancelamento", "Quero cancelar o pedido antes do envio."],
  ["Cobrança", "Fui cobrado duas vezes na fatura do cartão."],
  ["Garantia", "A cafeteira parou, ainda tenho garantia?"],
  ["Nota fiscal", document.body.dataset.nota ? `Preciso da nota fiscal do pedido ${document.body.dataset.nota}.` : "Preciso da segunda via da nota fiscal."],
  ["Dois motivos", "O celular veio com defeito e quero o reembolso integral."]];

/* dica ao passar o mouse, tocar ou focar */
const dica = $("#dica");
function mostrar(e, t) {
  dica.textContent = t; dica.hidden = false;
  const r = dica.getBoundingClientRect();
  dica.style.left = Math.max(8, Math.min(e.clientX + 14, innerWidth - r.width - 8)) + "px";
  dica.style.top = Math.max(8, e.clientY - r.height - 12) + "px";
}
document.addEventListener("pointermove", e => { const b = e.target.closest?.("[data-dica]"); if (b) mostrar(e, b.dataset.dica); else if (!e.target.closest?.("svg.linhas")) dica.hidden = true; });

const tabela = (cab, linhas) => `<table><thead><tr>${cab.map((c, i) => `<th${i ? ' class="num"' : ""}>${esc(c)}</th>`).join("")}</tr></thead><tbody>${linhas.map(l => `<tr>${l.map((v, i) => `<td${i ? ' class="num"' : ""}>${esc(v)}</td>`).join("")}</tr>`).join("")}</tbody></table>`;
const verTabela = (cab, linhas) => `<details><summary>Ver em tabela</summary>${tabela(cab, linhas)}</details>`;
const VAZIO = '<p class="nota">Nenhum atendimento com esses filtros.</p>';

function barras(el, itens, { fmt = num, cab, linhas, max }) {
  if (!itens.length) { el.innerHTML = VAZIO; return; }
  const m = max || Math.max(...itens.map(i => i.v)) || 1;
  el.innerHTML = itens.map(i => `<div class="barra" data-dica="${esc(i.dica || `${i.nome}: ${fmt(i.v)}`)}"><span>${esc(i.nome)}</span><span class="trilho"><i style="width:${(i.v / m * 100).toFixed(1)}%"></i><span class="val">${fmt(i.v)}</span></span></div>`).join("") +
    verTabela(cab, linhas || itens.map(i => [i.nome, fmt(i.v)]));
}

function linhas(el, pts, { fmt, rot, cab, marca, titulo, eixoX, teto }) {
  if (!pts.length) { el.innerHTML = VAZIO; return; }
  const L = 560, A = 270, e = 44, d = 16, t = 22, b = eixoX ? 46 : 28;
  const bruto = teto || Math.max(...pts.map(p => p.v)), passo = teto ? teto / 4 : [1, 2, 5, 10, 20, 25, 50, 100, 200].find(s => bruto / s <= 5) || 500;
  const M = teto || Math.ceil(bruto / passo) * passo;
  const x = i => e + (pts.length > 1 ? i / (pts.length - 1) : .5) * (L - e - d), y = v => A - b - v / M * (A - b - t);
  let g = "";
  for (let v = 0; v <= M + 1e-9; v += passo) g += `<path d="M${e} ${y(v)}H${L - d}" stroke="#e3e8ea"/><text x="${e - 8}" y="${y(v) + 4}" text-anchor="end">${fmt(v)}</text>`;
  const pulo = Math.ceil(pts.length / 13);
  g += pts.map((p, i) => i % pulo ? "" : `<text x="${x(i)}" y="${A - b + 18}" text-anchor="middle">${esc(rot(p))}</text>`).join("");
  if (eixoX) g += `<text x="${(e + L - d) / 2}" y="${A - 6}" text-anchor="middle">${esc(eixoX)}</text>`;
  if (marca) g += `<path d="M${x(marca.i)} ${t}V${A - b}" stroke="var(--tinta2)" stroke-width="1.5" stroke-dasharray="6 4"/><text x="${x(marca.i) + 8}" y="${A - b - 10}">${esc(marca.texto)}</text>`;
  el.innerHTML = `<svg class="linhas" viewBox="0 0 ${L} ${A}" role="img" aria-label="${esc(titulo)}">${g}<path d="${pts.map((p, i) => (i ? "L" : "M") + x(i).toFixed(1) + " " + y(p.v).toFixed(1)).join("")}" fill="none" stroke="var(--modo)" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/>
    <path class="cursor" stroke="#8a989f" visibility="hidden"/><circle class="bola" r="5" fill="var(--modo)" stroke="#fff" stroke-width="2" cx="${x(pts.length - 1)}" cy="${y(pts.at(-1).v)}"/></svg>` + verTabela(cab, pts.map(p => [rot(p), fmt(p.v)]));
  const svg = $("svg", el), bola = $(".bola", svg), cur = $(".cursor", svg);
  svg.onpointermove = ev => {
    const r = svg.getBoundingClientRect(), i = Math.max(0, Math.min(pts.length - 1, Math.round(((ev.clientX - r.left) / r.width * L - e) / (L - e - d) * (pts.length - 1))));
    bola.setAttribute("cx", x(i)); bola.setAttribute("cy", y(pts[i].v));
    cur.setAttribute("d", `M${x(i)} ${t}V${A - b}`); cur.setAttribute("visibility", "visible"); mostrar(ev, `${rot(pts[i])}: ${fmt(pts[i].v)}`);
  };
  svg.onpointerleave = () => { dica.hidden = true; cur.setAttribute("visibility", "hidden"); };
}

async function api(url, op) {
  const r = await fetch(url, op), j = await r.json().catch(() => ({}));
  if (r.status === 401) { location.href = "/entrar"; throw new Error("Entre de novo."); }
  if (!r.ok) throw new Error(j.erro || "O servidor não respondeu. Tente de novo.");
  return j;
}

const botaoNota = (id, bloqueio, texto = "Baixar PDF") => bloqueio ? `<small>${esc(bloqueio)}</small>` : `<form class="nf" method="post" action="/nota/${id}"><input type="hidden" name="csrf" value="${esc(document.body.dataset.csrf)}"><button class="leve">${texto}</button></form>`;

/* ---------- atendimento ---------- */
function desenharResposta(sec, r) {
  $(".resposta", sec).innerHTML = `<h2>${r.encontrou ? ($("#filtros") ? "Resposta ao cliente" : "Resposta") : "Sem resposta na base"}</h2><p class="quem">“${esc(r.pergunta)}”</p>
    ${r.tokens.map(t => `<span class="tok">${esc(t.nome)} <small>${esc(t.trechos.join(", "))}</small></span>`).join("") || (r.encontrou ? `<span class="tok">${esc(r.categoria)} <small>por semelhança</small></span>` : "")}
    ${r.aviso ? `<p class="aviso">${esc(r.aviso)}</p>` : ""}${r.blocos.map(b => `<p class="bloco">${esc(b)}</p>`).join("")}${r.nota ? botaoNota(r.nota, "", "Baixar nota fiscal em PDF") : ""}
    <p class="rodape">${r.historico ? `No histórico de ${esc(r.categoria.toLowerCase())}: ${num(r.historico.resolvidos)} casos resolvidos, em média em ${num(r.historico.horas)} horas. Solução mais comum: ${esc(r.historico.solucao.toLowerCase())}.<br>` : ""}${r.gerador ? esc(r.gerador) + ". " : ""}Tempo de processamento: ${num(r.ms, 1)} ms.</p>`;
  const nome = r.modo === "quantica" ? "fidelidade" : "similaridade";
  $(".evidencia", sec).innerHTML = !r.encontrou ? "" : `<div class="ev"><div><h3>Políticas consultadas</h3><ol>${r.fontes.map(f => `<li><strong>[${f.n}] ${esc(f.titulo)}</strong><small>${esc(f.categoria)}${f.base_legal ? ", " + esc(f.base_legal) : ""} · ${nome} ${num(f.score, 2)}</small></li>`).join("")}</ol></div>${!r.casos ? "" : `
    <div><h3>Casos parecidos já resolvidos</h3><ul>${r.casos.map(c => `<li>${esc(c.relato)}<br><small>Atendimento ${c.id}, ${data(c.aberto_em)}, ${esc(c.canal)} · ${esc(c.solucao)} · ${nome} ${num(c.score, 2)}</small></li>`).join("") || "<li>Nenhum caso resolvido parecido.</li>"}</ul></div>`}</div>`;
  if (r.modo === "quantica") desenharQuantico(r.quantico);
}
function desenharQuantico(q) {
  if (!q) { $("#kpis-q").innerHTML = $("#p0").textContent = ""; $("#g-fid").innerHTML = $("#g-grover").innerHTML = '<p class="nota">A última pergunta não encontrou documentos para medir.</p>'; return; }
  const g = q.grover;
  $("#kpis-q").innerHTML = [["Qubits no swap test", q.qubits_swap], ["Medições por documento", num(q.shots)], ["Maior fidelidade", num(q.topo[0].estimada, 3)], ["Rodadas de Grover", g.iteracoes], ["Chance no ponto ideal", pct(g.sucesso, 2)]].map(k => `<div class="kpi"><span>${k[0]}</span><b>${k[1]}</b></div>`).join("");
  const f3 = v => num(v, 3);
  $("#p0").textContent = `Nesta pergunta, com o documento mais próximo (${q.topo[0].nome}), o circuito completo dá P(0) = ${f3(q.p0)} e fidelidade ${f3(q.fidelidade_circuito)}.`;
  barras($("#g-fid"), q.topo.map(d => ({ nome: d.nome, v: d.estimada, dica: `${d.nome}\n${d.categoria}\nMedida: ${f3(d.estimada)}\nExata: ${f3(d.exata)}` })),
    { fmt: f3, cab: ["Documento", "Medida", "Exata", "Vezes medido no Grover"], linhas: q.topo.map(d => [d.nome, f3(d.estimada), f3(d.exata), d.medidas]) });
  linhas($("#g-grover"), g.curva.map((v, i) => ({ v, i })), { fmt: v => pct(v), rot: p => p.i, cab: ["Rodada", "Chance"], teto: 1, eixoX: "Rodadas de Grover", titulo: "Chance de medir um documento marcado por rodada de Grover", marca: { i: g.iteracoes, texto: `Ponto ideal: ${g.iteracoes}` } });
}
$$(".chat").forEach(sec => {
  const modo = sec.dataset.modo, form = $("form", sec), campo = $("textarea", sec), bot = $(".acao", sec);
  let vez = 0;
  sec.enviar = async q => {
    const n = ++vez; campo.value = q; bot.disabled = true; bot.textContent = "Buscando...";
    try {
      const r = await api("/api/perguntar", { method: "POST", headers: { "Content-Type": "application/json", "X-CSRF": document.body.dataset.csrf }, body: JSON.stringify({ pergunta: q, modo, shots: Number($("[name=shots]", sec)?.value) || undefined }) });
      if (n === vez) desenharResposta(sec, r);
    } catch (e) { if (n === vez) $(".resposta", sec).innerHTML = `<p class="aviso">${esc(e.message)}</p>`; }
    if (n === vez) { bot.disabled = false; bot.textContent = "Responder"; }
  };
  form.onsubmit = e => { e.preventDefault(); if (campo.value.trim()) sec.enviar(campo.value.trim()); };
  campo.onkeydown = e => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); form.requestSubmit(); } };
  EXEMPLOS.forEach(([nome, q]) => { const b = document.createElement("button"); b.type = "button"; b.textContent = nome; b.onclick = () => sec.enviar(q); $(".fichas", sec).append(b); });
});

/* ---------- painel ---------- */
let pagina = 1, pedidoPainel = 0;
const params = () => new URLSearchParams([...new FormData($("#filtros"))].filter(p => p[1]));
async function carregarPainel() {
  const n = ++pedidoPainel;
  try {
    const p = await api("/api/painel?" + params());
    if (n !== pedidoPainel) return;
    const k = p.kpis, tem = v => v !== null;
    $("#kpis").innerHTML = [["Atendimentos", num(k.total)], ["Resolvidos", k.total ? pct(k.resolvidos / k.total) : "–"], ["Tempo médio até resolver", tem(k.horas) ? num(k.horas) + " h" : "–"], ["Nota média (1 a 5)", tem(k.nota) ? num(k.nota, 1) : "–"], ["Valor devolvido", reais(k.devolvido)]].map(x => `<div class="kpi"><span>${x[0]}</span><b>${x[1]}</b></div>`).join("");
    barras($("#g-cat"), p.categorias.map(c => ({ nome: c.nome, v: c.n, dica: `${c.nome}\n${num(c.n)} atendimentos\nNota média: ${c.nota === null ? "–" : num(c.nota, 1)}\nDevolvido: ${reais(c.devolvido)}` })),
      { cab: ["Token", "Atendimentos", "Nota média", "Devolvido"], linhas: p.categorias.map(c => [c.nome, num(c.n), c.nota === null ? "–" : num(c.nota, 1), reais(c.devolvido)]) });
    linhas($("#g-mes"), p.meses.map(m => ({ v: m.n, m: MESES[m.mes.slice(5) - 1] })), { fmt: v => num(v), rot: q => q.m, cab: ["Mês", "Atendimentos"], titulo: "Atendimentos por mês" });
    barras($("#g-horas"), p.categorias.filter(c => c.horas !== null).sort((a, b) => b.horas - a.horas).map(c => ({ nome: c.nome, v: c.horas })), { cab: ["Token", "Horas"] });
    barras($("#g-sol"), p.solucoes.map(s => ({ nome: s.nome, v: s.n })), { cab: ["Solução", "Casos"] });
  } catch (e) { $("#kpis").innerHTML = `<p class="kpi">${esc(e.message)}</p>`; }
}
async function carregarTabela() {
  const p = params(); p.set("pagina", pagina);
  try {
    const r = await api("/api/atendimentos?" + p); pagina = r.pagina;
    $("#tabela").innerHTML = r.total ? `<table><thead><tr><th>Nº</th><th>Pedido</th><th>Aberto em</th><th>Token</th><th>Relato</th><th>Canal</th><th>Situação</th><th>Solução</th><th>Nota fiscal</th></tr></thead><tbody>${r.linhas.map(l => `<tr><td>${l.id}</td><td>${l.pedido_id}</td><td>${data(l.aberto_em)}</td><td>${esc(l.categoria)}</td><td>${esc(l.relato)}</td><td>${esc(l.canal)}</td><td>${esc(l.status)}</td><td>${esc(l.solucao || "–")}</td><td>${botaoNota(l.pedido_id, l.bloqueio_nota)}</td></tr>`).join("")}</tbody></table>` : VAZIO;
    $("#pag").textContent = `Página ${r.pagina} de ${r.paginas} (${num(r.total)} registros)`;
    $("#ant").disabled = r.pagina <= 1; $("#prox").disabled = r.pagina >= r.paginas;
  } catch (e) { $("#tabela").innerHTML = `<p class="nota">${esc(e.message)}</p>`; }
}
const recarregar = () => { pagina = 1; carregarPainel(); carregarTabela(); };
async function carregarPedidos() {
  const r = await api("/api/pedidos");
  $("#pedidos").innerHTML = r.length ? `<table><thead><tr><th>Pedido</th><th>Produto</th><th class="num">Valor</th><th>Compra</th><th>Entrega</th><th>Situação</th><th>Nota fiscal</th></tr></thead><tbody>${r.map(p => `<tr><td>${p.id}</td><td>${esc(p.produto)}</td><td class="num">${Number(p.valor).toLocaleString("pt-BR", { style: "currency", currency: "BRL" })}</td><td>${data(p.data_compra)}</td><td>${p.data_entrega ? data(p.data_entrega) : p.status === "Cancelado" ? "–" : "Prevista " + data(p.data_prevista)}</td><td>${esc(p.status)}</td><td>${botaoNota(p.id, p.bloqueio_nota)}</td></tr>`).join("")}</tbody></table>` : '<p class="nota">Você ainda não tem pedidos.</p>';
}
const gestor = !!$("#filtros");
if (gestor) {
$("#filtros").onchange = recarregar; $("#filtros").onreset = () => setTimeout(recarregar);
$("#ant").onclick = () => { pagina--; carregarTabela(); }; $("#prox").onclick = () => { pagina++; carregarTabela(); };
}

async function carregarComparacao() {
  const c = await api("/api/comparacao"), m = c.modos;
  $("#comparacao").innerHTML = tabela(["Acertos por token", "Clássica", "Quântica"], [...c.categorias.map(x => [x.nome, `${x.classica} de ${x.n}`, `${x.quantica} de ${x.n}`]),
    ["Token certo", pct(m.classica.acerto), pct(m.quantica.acerto)], ["Encaminhada a uma pessoa", pct(m.classica.humano), pct(m.quantica.humano)], ["Token errado", pct(m.classica.erro), pct(m.quantica.erro)]]) +
    `<p class="nota">${c.n} perguntas escritas à mão que não estão na base, com ${num(c.shots)} medições por documento.</p>`;
  $$("#comparacao tr").slice(-3).forEach(t => t.className = "total");
}

/* ---------- abas ---------- */
const abas = $$("[role=tab]"); let abriu = false;
function abrir(b, foco) {
  abas.forEach(a => { const s = a === b; a.setAttribute("aria-selected", s); a.tabIndex = s ? 0 : -1; $("#" + a.getAttribute("aria-controls")).hidden = !s; });
  if (foco) b.focus();
  const q = b.id === "aba-quantica"; history.replaceState(null, "", q ? "#quantica" : "#classica");
  if (q && !abriu) { abriu = true; $("#p-quantica .chat").enviar(EXEMPLOS[10][1]); carregarComparacao().catch(() => {}); }
}
abas.forEach((b, i) => { b.onclick = () => abrir(b); b.onkeydown = e => { if (e.key === "ArrowRight" || e.key === "ArrowLeft") abrir(abas[1 - i], true); }; });

$("#p-classica .chat").enviar(EXEMPLOS[0][1]);
if (gestor) recarregar(); else carregarPedidos().catch(e => { $("#pedidos").textContent = e.message; });
if (location.hash === "#quantica") abrir(abas[1]);
