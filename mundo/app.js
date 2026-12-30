/* Junta tudo: posição do cavaleiro, controles, estandarte, mapa e lista. */
(() => {
  const $ = id => document.getElementById(id);
  const NOME = { feito: 'Já no jogo', agora: 'Em construção', depois: 'Mais adiante' };
  const calmo = matchMedia('(prefers-reduced-motion: reduce)');
  const equipe = new URLSearchParams(location.search).has('equipe');
  const PASSO = 760, PARADA = 215; // distância entre marcos; onde o cavalo para antes de cada um
  const limita = (v, a, b) => Math.min(b, Math.max(a, v));

  // Monta o mundo a partir dos dados
  let x = 0; const marcos = [];
  const regioes = window.MUNDO.map(r => {
    const ini = x; x += 560;
    r.marcos.forEach((m, i) => { if (i) x += PASSO; marcos.push({ ...m, x, regiao: r }); });
    x += 420;
    return { ...r, ini, fim: x, feita: r.marcos.every(m => m.status === 'feito') };
  });
  const LARGURA = x, MIN = 90, MAX = LARGURA - 200;
  marcos.forEach(m => { m.regiao = regioes.find(r => r.id === m.regiao.id); });
  const parada = i => marcos[i].x - PARADA;

  const atual = Math.max(0, marcos.findIndex(m => m.status === 'agora'));
  const porHash = () => marcos.findIndex(m => '#' + m.id === location.hash);
  const cena = window.criarCena($('tela'), regioes, marcos, LARGURA);
  const est = { x: 0, v: 0, dir: 1, alvo: null, tecla: 0 };
  let mostrado = -2, regiaoAtual = null, arrasto = null, ultimo = 0, ativo = false;

  const inicial = porHash();
  if (inicial >= 0) est.x = parada(inicial);
  else if (calmo.matches) est.x = parada(atual);
  else { est.x = Math.max(MIN, parada(atual) - 900); est.alvo = parada(atual); } // abre já cavalgando até onde estamos
  cena.cam = est.x;

  /* ---------- controles ---------- */
  const ir = alvo => { alvo = limita(alvo, MIN, MAX); est.tecla = 0; if (calmo.matches) { est.x = alvo; est.v = 0; est.alvo = null; cena.cam = alvo; est.dir = 1; } else est.alvo = alvo; acordar(); };
  const irMarco = i => ir(parada(limita(i, 0, marcos.length - 1)));
  const onde = () => est.alvo ?? est.x;
  const proximo = d => {
    const p = onde();
    if (d > 0) { const i = marcos.findIndex((m, k) => parada(k) > p + 20); return i < 0 ? null : i; }
    for (let i = marcos.length - 1; i >= 0; i--) if (parada(i) < p - 20) return i;
    return null;
  };
  const passo = d => { const i = proximo(d); if (i !== null) irMarco(i); };
  $('voltar').onclick = () => passo(-1);
  $('seguir').onclick = () => passo(1);

  const TECLA = { ArrowRight: 1, d: 1, D: 1, ArrowLeft: -1, a: -1, A: -1 };
  addEventListener('keydown', e => {
    if ($('dialogo').open || e.target === $('posicao') || e.ctrlKey || e.metaKey || e.altKey || !TECLA[e.key]) return;
    e.preventDefault();
    if (calmo.matches) { if (!e.repeat) passo(TECLA[e.key]); return; }
    est.tecla = TECLA[e.key]; est.alvo = null; acordar();
  });
  addEventListener('keyup', e => { if (TECLA[e.key] === est.tecla) est.tecla = 0; });
  addEventListener('blur', () => { est.tecla = 0; });

  const tela = $('tela');
  tela.addEventListener('pointerdown', e => { arrasto = { px: e.clientX, x: est.x, moveu: false }; tela.setPointerCapture(e.pointerId); });
  tela.addEventListener('pointermove', e => {
    if (!arrasto) return; const d = arrasto.px - e.clientX;
    if (Math.abs(d) > 8) arrasto.moveu = true;
    if (arrasto.moveu) ir(arrasto.x + d * 2.4);
  });
  tela.addEventListener('pointerup', e => {
    if (arrasto && !arrasto.moveu) { // toque: vai até o marco tocado, ou até aquele ponto
      const mx = cena.mundoEm(e.clientX), i = marcos.findIndex(m => Math.abs(m.x - mx) < 170);
      i >= 0 ? irMarco(i) : ir(mx);
    }
    arrasto = null;
  });
  tela.addEventListener('pointercancel', () => { arrasto = null; });
  tela.addEventListener('wheel', e => { if (e.ctrlKey) return; e.preventDefault(); const d = (Math.abs(e.deltaX) > Math.abs(e.deltaY) ? e.deltaX : e.deltaY) * (e.deltaMode ? 30 : 1); ir(onde() + d * 1.6); }, { passive: false });

  /* ---------- barra do caminho ---------- */
  const faixa = $('posicao'); faixa.max = marcos.length - 1;
  faixa.addEventListener('input', () => irMarco(+faixa.value));
  $('nomes').innerHTML = regioes.map(r => `<button type="button" style="left:${r.ini / LARGURA * 100}%;width:${(r.fim - r.ini) / LARGURA * 100}%">${r.nome}</button>`).join('');
  [...$('nomes').children].forEach((b, i) => { b.onclick = () => irMarco(marcos.findIndex(m => m.regiao === regioes[i])); });

  let tw = 0, ficha = null;
  const NS = 'http://www.w3.org/2000/svg';
  // Os marcos ficam igualmente espaçados na barra, como no controle deslizante.
  const naBarra = wx => {
    const n = marcos.length; let i = marcos.findIndex((m, k) => parada(k) > wx);
    const u = i === 0 ? 0 : i < 0 ? n - 1 : i - 1 + (wx - parada(i - 1)) / (parada(i) - parada(i - 1));
    return 12 + u / (n - 1) * (tw - 24);
  };
  const ondaY = px => 26 + Math.sin(px / 38) * 5;
  function desenharBarra() {
    tw = $('mapa').clientWidth; const linha = (a, b) => { let d = ''; for (let p = a; p <= b; p += 6) d += `${d ? 'L' : 'M'}${p.toFixed(1)} ${ondaY(p).toFixed(1)}`; return d; };
    const pos = marcos.map((m, i) => 12 + i / (marcos.length - 1) * (tw - 24)), seguidos = marcos.findIndex(m => m.status !== 'feito'), ate = seguidos < 0 ? marcos.length : seguidos; // a linha dourada para no primeiro marco em aberto
    const r = tw < 420 ? 3.6 : 6;
    $('mapa').innerHTML = `<path d="${linha(12, tw - 12)}" fill="none" stroke="#6d565f" stroke-width="3" stroke-dasharray="3 7" stroke-linecap="round"/>`
      + `<path d="${linha(12, pos[Math.max(0, ate - 1)])}" fill="none" stroke="#f0c254" stroke-width="4" stroke-linecap="round"/>`
      + marcos.map((m, i) => { const p = pos[i], y = ondaY(p), f = { feito: '#f0c254', agora: '#e2542f', depois: '#160d14' }[m.status], s = m.status === 'depois' ? '#a58f94' : f; return `<rect x="${p - r}" y="${y - r}" width="${r * 2}" height="${r * 2}" transform="rotate(45 ${p} ${y})" fill="${f}" stroke="${s}" stroke-width="2"/>`; }).join('');
    ficha = document.createElementNS(NS, 'g');
    ficha.innerHTML = '<path d="M-13 -9 L-13 -31 Q0 -36 13 -31 L13 -9 Q9 2 0 8 Q-9 2 -13 -9Z" fill="#a8232d" stroke="#f8efe0" stroke-width="2"/><path d="M-6 -4 Q-4 -13 -8 -17 Q-2 -26 4 -25 L4 -29 L7 -24 Q9 -19 9 -15 L5 -14 L1 -16 Q5 -10 6 -4Z" fill="#f8efe0"/>';
    $('mapa').append(ficha);
    [...$('nomes').children].forEach((b, k) => { const ids = marcos.map((m, i) => m.regiao === regioes[k] ? i : -1).filter(i => i >= 0), meio = (tw - 24) / (marcos.length - 1); const a = pos[ids[0]] - meio / 2, z = pos[ids[ids.length - 1]] + meio / 2; b.style.left = a + 'px'; b.style.width = z - a + 'px'; });
  }

  /* ---------- lista ---------- */
  const feitos = marcos.filter(m => m.status === 'feito').length;
  $('lista').innerHTML = `<p>${feitos} de ${marcos.length} marcos já estão no jogo. A ordem do que vem depois pode mudar conforme a gente constrói e ouve quem joga.</p>`
    + regioes.map(r => `<section><h3>${r.nome}</h3>${r.marcos.map(m => `<article><span class="status ${m.status}"><i></i><span>${NOME[m.status]}</span></span><h4><button type="button" data-ir="${m.id}">${m.titulo}</button></h4><p>${m.texto}</p></article>`).join('')}</section>`).join('');
  $('lista').onclick = e => { const b = e.target.closest('[data-ir]'); if (!b) return; $('dialogo').close(); irMarco(marcos.findIndex(m => m.id === b.dataset.ir)); };
  $('abrir-lista').onclick = () => { est.tecla = 0; $('dialogo').showModal(); };
  $('fechar-lista').onclick = () => $('dialogo').close();
  $('dialogo').onclick = e => { if (e.target === $('dialogo')) $('dialogo').close(); };

  /* ---------- textos na tela ---------- */
  function atualizar() {
    const r = regioes.find(k => est.x + PARADA < k.fim) || regioes[regioes.length - 1];
    if (r !== regiaoAtual) {
      const primeira = !regiaoAtual; regiaoAtual = r;
      const troca = () => { $('regiao').querySelector('h1').textContent = regiaoAtual.nome; $('regiao').querySelector('p').textContent = regiaoAtual.lore; $('regiao').classList.remove('troca'); };
      if (primeira) troca(); else { $('regiao').classList.add('troca'); setTimeout(troca, 330); }
      $('curto').textContent = r.nome;
      [...$('nomes').children].forEach((b, i) => b.setAttribute('aria-current', regioes[i] === r));
    }
    let perto = marcos.findIndex((m, i) => Math.abs(est.x - parada(i)) < 235);
    if (Math.abs(est.v) > 620) perto = -1; // em viagem longa, o estandarte só desce na chegada
    if (perto !== mostrado) {
      mostrado = perto; const el = $('cartao');
      if (perto < 0) el.classList.add('longe');
      else {
        const m = marcos[perto]; el.querySelector('.status').className = 'status ' + m.status; el.querySelector('.status span').textContent = NOME[m.status];
        el.querySelector('h2').textContent = m.titulo; el.querySelector('p').textContent = m.texto;
        $('tecnico').hidden = !equipe; $('tecnico').href = 'ROADMAP-equipe.html#' + m.id;
        el.classList.remove('longe');
      }
    }
    if (ficha) { const p = naBarra(est.x); ficha.setAttribute('transform', `translate(${p.toFixed(1)} ${(ondaY(p) - 4).toFixed(1)}) scale(.82)`); }
    let i = 0; marcos.forEach((m, k) => { if (Math.abs(parada(k) - est.x) < Math.abs(parada(i) - est.x)) i = k; });
    if (document.activeElement !== faixa || est.alvo === null) faixa.value = i;
    faixa.setAttribute('aria-valuetext', `${marcos[i].titulo}, ${NOME[marcos[i].status]}`);
    $('voltar').disabled = proximo(-1) === null; $('seguir').disabled = proximo(1) === null;
  }

  /* ---------- laço ---------- */
  function mover(dt) {
    let quer = 0;
    if (est.alvo !== null) {
      const d = est.alvo - est.x, a = Math.abs(d);
      if (a < 1.5) { est.x = est.alvo; est.alvo = null; est.v = 0; if (!est.tecla) est.dir = 1; }
      else quer = Math.sign(d) * Math.min(a > 1700 ? 2300 : 560, Math.sqrt(2 * 520 * a) * 0.72, a / dt);
    } else quer = est.tecla * 520;
    const acel = (Math.abs(quer) > 600 || Math.abs(est.v) > 600 ? 3200 : 760) * dt;
    est.v += limita(quer - est.v, -acel, acel);
    if (est.alvo !== null && Math.abs(est.v) > Math.abs(quer) && Math.sign(est.v) === Math.sign(quer)) est.v = quer;
    if (Math.abs(est.v) > 4) est.dir = Math.sign(est.v);
    est.x += est.v * dt;
    if (est.x < MIN || est.x > MAX) { est.x = limita(est.x, MIN, MAX); est.v = 0; }
    cena.cam += (est.x - cena.cam) * (1 - Math.exp(-dt * 9));
  }
  function quadro(agora) {
    if (calmo.matches) { ativo = false; cena.quadro(est, 0); atualizar(); return; }
    const dt = Math.min(0.05, (agora - ultimo) / 1000 || 0.016); ultimo = agora;
    if (!$('dialogo').open) { mover(dt); cena.quadro(est, dt); atualizar(); }
    requestAnimationFrame(quadro);
  }
  function acordar() { if (!ativo) { ativo = true; requestAnimationFrame(quadro); } }
  cena.aoCarregar = acordar;
  calmo.addEventListener('change', acordar);
  addEventListener('hashchange', () => { const i = porHash(); if (i >= 0) irMarco(i); });
  function medir() { const w = innerWidth, h = innerHeight; cena.medir(w, h, document.querySelector('footer').offsetHeight, w < 980 && h > 560); desenharBarra(); acordar(); }
  addEventListener('resize', medir);
  window.__mundo = { est, cena, marcos, irMarco };
  medir();
})();
