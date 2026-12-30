/* Cenário: céu, camadas em paralaxe, construções de cada marco e o cavaleiro. */
(() => {
  const TAU = Math.PI * 2;
  const hex = h => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16));
  const mix = (a, b, t) => [0, 1, 2].map(i => a[i] + (b[i] - a[i]) * t);
  const cor = (a, o = 1) => `rgba(${a[0] | 0},${a[1] | 0},${a[2] | 0},${o})`;
  const acaso = n => { const s = Math.sin(n * 127.1 + 11.7) * 43758.5453; return s - Math.floor(s); };
  const limita = (v, a, b) => Math.min(b, Math.max(a, v));

  // topo e meio do céu, horizonte, serra longe, serra perto, mata, chão, luz de borda
  const NOMES = ['topo', 'meio', 'hor', 'longe', 'serra', 'mata', 'chao', 'luz'];
  const paleta = (...c) => Object.fromEntries(NOMES.map((n, i) => [n, hex(c[i])]));
  const BIOMAS = {
    cidadela:  paleta('#3d6485', '#d08d6c', '#ffdf9f', '#a8818a', '#75607a', '#4a3e5c', '#2a2536', '#ffd793'),
    portao:    paleta('#2c1f42', '#a63d31', '#ffa550', '#863c43', '#54283a', '#341d2f', '#1c1222', '#ffab63'),
    selvagens: paleta('#061d1f', '#11504a', '#86cfa8', '#27695f', '#164844', '#0b2f30', '#061819', '#9ceabf'),
    cidade:    paleta('#0a1231', '#2a4f8e', '#b3cdf0', '#456aa5', '#284578', '#172b52', '#0b152d', '#cbe0ff'),
    obsidiana: paleta('#13060b', '#641315', '#ff6630', '#651a1a', '#3b1014', '#210a0f', '#110508', '#ff8450'),
    picos:     paleta('#050d26', '#1d607e', '#dcf6f1', '#86bccb', '#4a889e', '#265469', '#a9cad6', '#ffffff')
  };
  const LUA = { cidadela: '#fff0c8', portao: '#ffd08a', selvagens: '#dcffe9', cidade: '#f3f7ff', obsidiana: '#ff9a62', picos: '#f2ffff' };

  window.criarCena = (tela, regioes, marcos, largura) => {
    const c = tela.getContext('2d', { alpha: false });
    let W = 0, H = 0, Z = 1, chaoY = 0, ancora = 0, P = null, t = 0;
    const cavaleiro = window.criarCavaleiro(() => api.aoCarregar && api.aoCarregar());
    const poeira = [];

    const brilho = (r, g, b) => {
      const k = document.createElement('canvas'); k.width = k.height = 128;
      const x = k.getContext('2d'), gr = x.createRadialGradient(64, 64, 0, 64, 64, 64);
      gr.addColorStop(0, `rgba(${r},${g},${b},.75)`); gr.addColorStop(0.3, `rgba(${r},${g},${b},.25)`); gr.addColorStop(1, `rgba(${r},${g},${b},0)`);
      x.fillStyle = gr; x.fillRect(0, 0, 128, 128); return k;
    };
    const QUENTE = brilho(255, 170, 80), FRIO = brilho(170, 235, 255), VERDE = brilho(150, 255, 190);

    // Artes do próprio jogo, escurecidas para combinar com o cenário.
    const artes = {};
    const arte = (nome, forca) => {
      const chave = nome + forca; if (artes[chave]) return artes[chave].pronta;
      const a = artes[chave] = { pronta: null }, im = new Image();
      im.onload = () => {
        const k = document.createElement('canvas'); k.width = im.width; k.height = im.height;
        const x = k.getContext('2d'); x.drawImage(im, 0, 0);
        x.globalCompositeOperation = 'source-atop'; x.globalAlpha = forca; x.fillStyle = '#120c18'; x.fillRect(0, 0, k.width, k.height);
        a.pronta = k; api.aoCarregar && api.aoCarregar();
      };
      im.src = `mundo/arte/${nome}.webp`; return null;
    };

    const solo = x => Math.sin(x / 330) * 13 + Math.sin(x / 141 + 1) * 6;
    const regiaoEm = x => regioes.find(r => x < r.fim) || regioes[regioes.length - 1];
    const tom = r => {
      const b = BIOMAS[r.bioma];
      // Terra conquistada amanhece: se todos os marcos estão feitos, o céu clareia.
      if (!r.feita || r.bioma === 'cidadela') return b;
      return Object.fromEntries(NOMES.map(n => [n, mix(b[n], BIOMAS.cidadela[n], 0.55)]));
    };
    function paletaEm(x) {
      const r = regiaoEm(x), i = regioes.indexOf(r), F = 420;
      let outra = null, k = 0;
      if (r.fim - x < F && regioes[i + 1]) { outra = regioes[i + 1]; k = (1 - (r.fim - x) / F) / 2; }
      else if (x - r.ini < F && i > 0) { outra = regioes[i - 1]; k = (1 - (x - r.ini) / F) / 2; }
      const a = tom(r); if (!outra) return { ...a, lua: hex(LUA[r.bioma]) };
      const b = tom(outra), o = {};
      NOMES.forEach(n => { o[n] = mix(a[n], b[n], k); });
      o.lua = mix(hex(LUA[r.bioma]), hex(LUA[outra.bioma]), k); return o;
    }

    /* ---------- formas ---------- */
    const pol = (...p) => { c.beginPath(); c.moveTo(p[0], p[1]); for (let i = 2; i < p.length; i += 2) c.lineTo(p[i], p[i + 1]); c.closePath(); c.fill(); };
    let base, borda, escuro; // cores correntes da pedra
    const pedra = (x, y, w, h) => { // canto inferior esquerdo
      c.fillStyle = base; c.fillRect(x, y - h, w, h);
      c.fillStyle = borda; c.fillRect(x + w - Math.min(5, w * 0.14), y - h, Math.min(5, w * 0.14), h);
    };
    const ameias = (x, y, w, n) => { const p = w / (n * 2 - 1); for (let i = 0; i < n; i++) pedra(x + i * 2 * p, y, p, p * 1.1); };
    const telhado = (x, y, w, h) => { c.fillStyle = escuro; pol(x - w * 0.12, y, x + w / 2, y - h, x + w * 1.12, y); c.fillStyle = borda; pol(x + w / 2, y - h, x + w * 1.12, y, x + w * 0.96, y); };
    const janela = (x, y, w, h, tomj = '#ffc56b') => { c.fillStyle = tomj; c.beginPath(); c.moveTo(x - w / 2, y); c.lineTo(x - w / 2, y - h * 0.6); c.quadraticCurveTo(x - w / 2, y - h, x, y - h * 1.15); c.quadraticCurveTo(x + w / 2, y - h, x + w / 2, y - h * 0.6); c.lineTo(x + w / 2, y); c.fill(); };
    const arco = (x, y, w, h, esp) => { // vão ogival
      c.fillStyle = base; c.beginPath();
      c.moveTo(x - w / 2 - esp, y); c.lineTo(x - w / 2 - esp, y - h * 0.62); c.quadraticCurveTo(x - w / 2 - esp, y - h * 1.02, x, y - h - esp * 1.5);
      c.quadraticCurveTo(x + w / 2 + esp, y - h * 1.02, x + w / 2 + esp, y - h * 0.62); c.lineTo(x + w / 2 + esp, y); c.lineTo(x + w / 2, y);
      c.lineTo(x + w / 2, y - h * 0.6); c.quadraticCurveTo(x + w / 2, y - h * 0.9, x, y - h); c.quadraticCurveTo(x - w / 2, y - h * 0.9, x - w / 2, y - h * 0.6); c.lineTo(x - w / 2, y); c.closePath(); c.fill();
      c.fillStyle = borda; c.fillRect(x + w / 2 + esp - 4, y - h * 0.62, 4, h * 0.62); c.fillRect(x - w / 2 - 4, y - h * 0.6, 4, h * 0.6);
    };
    const luzir = (x, y, r, g = QUENTE, f = 1) => { c.globalCompositeOperation = 'lighter'; c.globalAlpha = f; c.drawImage(g, x - r, y - r, r * 2, r * 2); c.globalAlpha = 1; c.globalCompositeOperation = 'source-over'; };
    const chama = (x, y, s, sem = 0) => {
      const f = 1 + Math.sin(t * 9 + sem) * 0.08 + Math.sin(t * 15 + sem * 2) * 0.06, v = Math.sin(t * 5 + sem) * s * 0.16;
      luzir(x, y - s * 0.5, Math.min(s * 4.2, 210) * f, QUENTE, s > 50 ? 0.5 : 1);
      [['#f2622a', 1], ['#ffb03f', 0.66], ['#fff0b0', 0.34]].forEach(([k, e]) => {
        const w = s * 0.42 * e, h = s * 1.35 * e * f; c.fillStyle = k; c.beginPath(); c.moveTo(x + v * e, y - h);
        c.bezierCurveTo(x + w * 0.4, y - h * 0.6, x + w * 1.3, y - h * 0.4, x + w, y - h * 0.14); c.quadraticCurveTo(x, y + h * 0.12, x - w, y - h * 0.14);
        c.bezierCurveTo(x - w * 1.2, y - h * 0.5, x - w * 0.2, y - h * 0.55, x + v * e, y - h); c.fill();
      });
    };
    const flamula = (x, y, w, h, k = '#a8232d', k2 = '#7a1720') => { // pende e ondula
      const o = Math.sin(t * 2 + x) * w * 0.08; c.fillStyle = k; pol(x, y, x + w, y, x + w + o, y + h, x + w / 2 + o, y + h * 0.82, x + o, y + h); c.fillStyle = k2; pol(x, y, x + w * 0.24, y, x + w * 0.24 + o, y + h * 0.91, x + o, y + h);
    };
    const mastro = (x, y, h, k) => { c.fillStyle = escuro; c.fillRect(x - 2, y - h, 4, h); const o = Math.sin(t * 3 + x) * 5; c.fillStyle = k || '#a8232d'; pol(x + 2, y - h, x + 46, y - h + 8 + o, x + 34, y - h + 15 + o, x + 46, y - h + 24 + o, x + 2, y - h + 28); };
    const figura = (nome, x, y, h, forca = 0.5, vira = false, aura) => {
      const im = arte(nome, forca); if (aura) luzir(x, y - h * 0.5, h * 0.75, aura, 0.5); if (!im) return;
      const w = h * im.width / im.height; c.save(); c.translate(x, y); if (vira) c.scale(-1, 1); c.drawImage(im, -w / 2, -h, w, h); c.restore();
    };
    const espada = (x, y, l, ang) => { c.save(); c.translate(x, y); c.rotate(ang); c.fillStyle = '#dfe6ec'; pol(-4, 0, -4, -l + 12, 0, -l, 4, -l + 12, 4, 0); c.fillStyle = '#8a95a3'; pol(-4, 0, -4, -l + 12, 0, -l, 0, 0); c.fillStyle = '#d2a64f'; c.fillRect(-14, 0, 28, 6); c.fillRect(-3, 6, 6, 18); c.beginPath(); c.arc(0, 27, 5, 0, TAU); c.fill(); c.restore(); };
    const escudo = (x, y, s) => {
      const f = k => { c.beginPath(); c.moveTo(x - s * k, y - s * 1.1 * k); c.quadraticCurveTo(x - s * 0.4 * k, y - s * 1.05 * k, x, y - s * 1.35 * k); c.quadraticCurveTo(x + s * 0.4 * k, y - s * 1.05 * k, x + s * k, y - s * 1.1 * k); c.lineTo(x + s * k, y + s * 0.2 * k); c.quadraticCurveTo(x + s * 0.8 * k, y + s * 0.95 * k, x, y + s * 1.35 * k); c.quadraticCurveTo(x - s * 0.8 * k, y + s * 0.95 * k, x - s * k, y + s * 0.2 * k); c.closePath(); c.fill(); };
      c.fillStyle = '#d2a64f'; f(1); c.fillStyle = '#7a1720'; f(0.86); espada(x - s * 0.42, y + s * 0.42, s * 1.35, 0.72); espada(x + s * 0.42, y + s * 0.42, s * 1.35, -0.72);
    };

    /* ---------- marcos ---------- */
    const MARCOS = {
      arena(x, y) {
        for (let i = -2; i <= 2; i++) arco(x + i * 58, y, 34, 96, 12);
        for (let i = -1; i <= 2; i++) { arco(x + i * 58 - 29, y - 112, 26, 66, 12); }
        pedra(x - 146, y - 100, 292, 14); pedra(x - 88, y - 184, 175, 12); mastro(x - 70, y - 196, 70); mastro(x + 60, y - 196, 70);
        espada(x, y - 40, 74, 0.5); espada(x, y - 40, 74, -0.5);
      },
      podio(x, y) {
        pedra(x - 96, y, 62, 46); pedra(x + 34, y, 62, 32); pedra(x - 36, y, 72, 78);
        figura('ladino', x - 65, y - 44, 104, 0.12); figura('mago', x + 65, y - 30, 104, 0.12); figura('guerreiro', x, y - 76, 122, 0.05, false, QUENTE);
        c.fillStyle = '#ffd36e'; pol(x - 16, y - 212, x - 20, y - 232, x - 8, y - 222, x, y - 238, x + 8, y - 222, x + 20, y - 232, x + 16, y - 212);
      },
      mercado(x, y) {
        c.fillStyle = escuro; c.fillRect(x - 92, y - 126, 7, 126); c.fillRect(x + 85, y - 126, 7, 126); luzir(x, y - 72, 120);
        c.fillStyle = escuro; c.fillRect(x - 84, y - 48, 168, 48); c.fillStyle = borda; c.fillRect(x - 90, y - 54, 180, 6);
        for (let i = 0; i < 8; i++) { c.fillStyle = i % 2 ? '#efe3cc' : '#a8232d'; const a = x - 108 + i * 27, b = x - 76 + i * 19; c.beginPath(); c.moveTo(b, y - 172); c.lineTo(b + 19, y - 172); c.lineTo(a + 27, y - 122); c.arc(a + 13.5, y - 122, 13.5, 0, Math.PI); c.closePath(); c.fill(); }
        ['#c0392b', '#3f7fc4', '#4ca866'].forEach((k, i) => { const a = x - 52 + i * 34; c.fillStyle = k; c.beginPath(); c.arc(a, y - 65, 11, 0, TAU); c.fill(); c.fillStyle = '#efe3cc'; c.fillRect(a - 4, y - 84, 8, 10); });
        c.fillStyle = '#d2a64f'; c.beginPath(); c.ellipse(x + 56, y - 60, 18, 8, 0, 0, TAU); c.fill(); escudo(x, y - 190, 22);
      },
      bau(x, y) {
        pedra(x - 100, y, 200, 22); pedra(x - 78, y - 22, 156, 18); luzir(x, y - 96, 170);
        c.fillStyle = '#4a2a1d'; c.beginPath(); c.moveTo(x - 60, y - 92); c.lineTo(x - 52, y - 142); c.quadraticCurveTo(x, y - 166, x + 52, y - 142); c.lineTo(x + 60, y - 92); c.fill();
        c.fillStyle = '#ffd36e'; c.beginPath(); c.ellipse(x, y - 90, 54, 17, 0, Math.PI, TAU); c.fill();
        for (let i = 0; i < 9; i++) { c.fillStyle = i % 3 ? '#ffe7a3' : '#e0a73f'; c.beginPath(); c.arc(x - 44 + i * 11, y - 93 - acaso(i) * 9, 6, 0, TAU); c.fill(); }
        c.fillStyle = '#6b3d26'; c.fillRect(x - 62, y - 90, 124, 50); c.fillStyle = '#d2a64f'; c.fillRect(x - 62, y - 90, 124, 7); c.fillRect(x - 46, y - 90, 9, 50); c.fillRect(x + 37, y - 90, 9, 50); c.fillRect(x - 10, y - 88, 20, 22); c.fillStyle = '#2a1712'; c.fillRect(x - 2, y - 80, 4, 9);
        for (let i = 0; i < 5; i++) { const u = (t * 0.35 + i / 5) % 1, a = x - 46 + acaso(i + 4) * 92; c.globalAlpha = Math.sin(u * Math.PI); c.fillStyle = '#fff0b0'; pol(a, y - 116 - u * 90, a + 5, y - 109 - u * 90, a, y - 102 - u * 90, a - 5, y - 109 - u * 90); c.globalAlpha = 1; }
      },
      brasao(x, y) { pedra(x - 82, y, 164, 24); pedra(x - 60, y - 24, 120, 20); pedra(x - 30, y - 44, 60, 34); luzir(x, y - 150, 150, QUENTE, 0.7); escudo(x, y - 150, 62); },
      pergaminho(x, y) {
        c.fillStyle = escuro; c.fillRect(x - 78, y - 200, 9, 200); c.fillRect(x + 69, y - 200, 9, 200); telhado(x - 88, y - 192, 176, 34);
        c.fillStyle = '#e9d8b0'; c.fillRect(x - 58, y - 180, 116, 134); c.fillStyle = '#cbb383'; c.fillRect(x - 64, y - 186, 128, 11); c.fillRect(x - 64, y - 50, 128, 11);
        ['#8b95a5', '#4ca866', '#3f7fc4', '#9254c8', '#d99a2b', '#d13c76'].forEach((k, i) => { c.fillStyle = k; c.fillRect(x - 46, y - 164 + i * 18, 92 - i * 14, 9); });
      },
      corvos(x, y) {
        pedra(x - 32, y, 64, 168); pedra(x - 42, y - 160, 84, 14); telhado(x - 38, y - 174, 76, 66); [[-12, 60], [12, 100], [-8, 140]].forEach(([a, b]) => janela(x + a, y - b, 13, 20));
        const corvo = (a, b, s, f) => { const z = Math.sin(t * 8 + f) * s * 0.55; c.fillStyle = '#17121c'; pol(a - s, b - z, a - s * 0.3, b - s * 0.22, a, b - s * 0.05, a + s * 0.3, b - s * 0.22, a + s, b - z, a + s * 0.15, b + s * 0.26, a - s * 0.15, b + s * 0.26); };
        for (let i = 0; i < 4; i++) { const u = t * (0.35 + i * 0.05) + i * 1.7; corvo(x + Math.cos(u) * (84 + i * 14), y - 190 - i * 22 + Math.sin(u * 1.4) * 18, 17, i); }
        const u = t * 0.35; c.fillStyle = '#efe3cc'; c.fillRect(x + Math.cos(u) * 84 - 7, y - 182 + Math.sin(u * 1.4) * 18, 14, 9);
      },
      degraus(x, y) { // pedras que sobem com a faixa de nível de cada zona
        [['10', 62], ['20', 112], ['30', 166]].forEach(([n, h], i) => {
          const a = x - 96 + i * 66; pedra(a, y, 60, h); c.fillStyle = borda; c.fillRect(a, y - h, 60, 4);
          c.fillStyle = '#ffd36e'; c.font = "600 30px 'Grenze Gotisch', Georgia, serif"; c.textAlign = 'center'; c.fillText(n, a + 28, y - h + 38);
        });
        chama(x + 66, y - 168, 34, 3);
      },
      portais(x, y) {
        [['#2f7d57', '#0d3527'], ['#e07b3a', '#4a1414'], ['#9fdcf0', '#275a7c']].forEach(([a, b], i) => {
          const px = x + (i - 1) * 104, h = i === 1 ? 190 : 150; const g = c.createLinearGradient(0, y - h, 0, y); g.addColorStop(0, b); g.addColorStop(0.75, a); g.addColorStop(1, b);
          c.save(); c.fillStyle = g; c.beginPath(); c.moveTo(px - 35, y); c.lineTo(px - 35, y - h * 0.6); c.quadraticCurveTo(px - 35, y - h * 0.9, px, y - h); c.quadraticCurveTo(px + 35, y - h * 0.9, px + 35, y - h * 0.6); c.lineTo(px + 35, y); c.fill(); c.clip();
          c.fillStyle = b; pol(px - 40, y, px - 40, y - 50, px - 14, y - 84, px + 8, y - 44, px + 24, y - 70, px + 40, y - 40, px + 40, y); c.fillStyle = 'rgba(255,255,255,.75)'; c.beginPath(); c.arc(px + 12, y - h * 0.68, 8, 0, TAU); c.fill(); c.restore();
          arco(px, y, 70, h, 13);
        });
      },
      titan(x, y) { const r = Math.sin(t * 1.1) * 5; figura('solarius', x + 70, y + 26 + r, 430, 0.62, false, VERDE); c.fillStyle = 'rgba(6,18,18,.85)'; c.fillRect(x - 66, y - 442, 272, 13); c.fillStyle = '#c22f3b'; c.fillRect(x - 63, y - 439, 266, 7); },
      ninho(x, y) {
        c.fillStyle = base; c.beginPath(); c.moveTo(x - 30, y); c.bezierCurveTo(x - 8, y - 50, x - 40, y - 80, x - 14, y - 128); c.lineTo(x + 14, y - 128); c.bezierCurveTo(x + 4, y - 80, x + 22, y - 40, x + 36, y); c.fill();
        c.strokeStyle = base; c.lineWidth = 12; c.lineCap = 'round'; c.beginPath(); c.moveTo(x, y - 90); c.quadraticCurveTo(x + 54, y - 112, x + 82, y - 176); c.moveTo(x - 8, y - 100); c.quadraticCurveTo(x - 50, y - 126, x - 62, y - 172); c.stroke();
        luzir(x, y - 160, 90, VERDE); [['#cfe8d6', -24], ['#8fc6dd', 2], ['#d9a3a0', 27]].forEach(([k, d], i) => { c.fillStyle = k; c.beginPath(); c.ellipse(x + d, y - 156, 14, 20, Math.sin(t * 3 + i * 2) * 0.09, 0, TAU); c.fill(); c.fillStyle = 'rgba(20,30,40,.3)'; c.beginPath(); c.arc(x + d - 4, y - 160, 3, 0, TAU); c.arc(x + d + 4, y - 150, 2.4, 0, TAU); c.fill(); });
        c.strokeStyle = '#3e2b22'; c.lineWidth = 5; for (let i = 0; i < 5; i++) { c.beginPath(); c.moveTo(x - 58 + i * 3, y - 154 + i * 6); c.quadraticCurveTo(x, y - 122 + i * 5, x + 58 - i * 3, y - 154 + i * 6); c.stroke(); }
        const b = y - 196; c.fillStyle = '#0c1417'; c.beginPath(); c.ellipse(x + 84, b + 6, 11, 17, 0.4, 0, TAU); c.fill(); c.beginPath(); c.arc(x + 76, b - 12, 9, 0, TAU); c.fill(); pol(x + 69, b - 15, x + 55, b - 9, x + 69, b - 7); pol(x + 82, b + 16, x + 104, b + 36, x + 94, b + 8); c.fillStyle = '#ff7a4a'; c.beginPath(); c.arc(x + 73, b - 14, 2, 0, TAU); c.fill();
      },
      sino(x, y) {
        arco(x, y, 104, 208, 18); pedra(x - 92, y, 184, 12); c.save(); c.translate(x, y - 192); c.rotate(Math.sin(t * 1.9) * 0.2); c.fillStyle = '#3e2b22'; c.fillRect(-32, -5, 64, 8);
        c.fillStyle = '#8f6f35'; c.beginPath(); c.moveTo(-15, 4); c.quadraticCurveTo(-24, 58, -42, 76); c.lineTo(42, 76); c.quadraticCurveTo(24, 58, 15, 4); c.fill(); c.fillStyle = '#d2a64f'; c.beginPath(); c.moveTo(4, 4); c.quadraticCurveTo(12, 58, 22, 76); c.lineTo(42, 76); c.quadraticCurveTo(24, 58, 15, 4); c.fill(); c.fillStyle = '#4b391d'; c.beginPath(); c.arc(0, 82, 8, 0, TAU); c.fill(); c.restore();
        c.strokeStyle = borda; c.lineWidth = 2; for (let i = 0; i < 3; i++) { const u = (t * 0.4 + i / 3) % 1; c.globalAlpha = (1 - u) * 0.6; c.beginPath(); c.arc(x, y - 122, 60 + u * 90, -0.5, 0.5); c.stroke(); c.beginPath(); c.arc(x, y - 122, 60 + u * 90, Math.PI - 0.5, Math.PI + 0.5); c.stroke(); } c.globalAlpha = 1;
      },
      chefes(x, y) { pedra(x - 160, y, 104, 26); pedra(x - 50, y, 104, 40); pedra(x + 60, y, 112, 26); figura('fenrir', x - 108, y - 22, 118, 0.42, true); figura('ignis', x + 2, y - 36, 158, 0.42); figura('malakor', x + 114, y - 22, 150, 0.42); },
      taverna(x, y) {
        pedra(x - 94, y, 170, 92); c.fillStyle = escuro; pol(x - 114, y - 90, x - 66, y - 170, x + 50, y - 170, x + 96, y - 90); c.fillStyle = borda; pol(x + 50, y - 170, x + 96, y - 90, x + 88, y - 90, x + 44, y - 170); pedra(x - 60, y - 150, 22, 52);
        luzir(x - 10, y - 40, 150); janela(x - 58, y - 28, 26, 36); janela(x + 44, y - 28, 26, 36); janela(x - 8, y, 34, 58, '#3e2b22'); janela(x - 8, y - 112, 20, 26);
        c.fillStyle = escuro; c.fillRect(x + 76, y - 96, 42, 4); c.save(); c.translate(x + 102, y - 92); c.rotate(Math.sin(t * 1.7) * 0.1); c.fillStyle = '#d2a64f'; c.fillRect(-15, 6, 30, 28); c.fillStyle = '#4a2a1d'; c.fillRect(-7, 13, 11, 14); c.fillRect(4, 16, 4, 7); c.fillStyle = '#fff'; c.fillRect(-7, 11, 11, 4); c.restore();
        for (let i = 0; i < 3; i++) { const u = (t * 0.22 + i / 3) % 1; c.globalAlpha = Math.sin(u * Math.PI); c.fillStyle = '#efe3cc'; const a = x - 60 + i * 50, b = y - 180 - u * 60; c.beginPath(); c.ellipse(a, b, 20, 12, 0, 0, TAU); c.fill(); pol(a - 10, b + 8, a - 14, b + 20, a + 2, b + 10); c.fillStyle = '#39506f'; [-7, 0, 7].forEach(d => { c.beginPath(); c.arc(a + d, b, 2, 0, TAU); c.fill(); }); c.globalAlpha = 1; }
      },
      encruzilhada(x, y) {
        c.fillStyle = '#3e2b22'; c.fillRect(x - 7, y - 196, 14, 196); const p = (yy, d, w, k) => { c.fillStyle = k; pol(x - d * 14, yy, x + d * w, yy, x + d * (w + 20), yy + 15, x + d * w, yy + 30, x - d * 14, yy + 30); };
        p(y - 184, 1, 84, '#8c5f3e'); p(y - 144, -1, 78, '#a87850'); p(y - 104, 1, 60, '#8c5f3e'); figura('mago', x - 72, y, 116, 0.35); figura('guerreiro', x + 74, y, 118, 0.35, true); chama(x, y - 200, 20);
      },
      espelho(x, y) {
        pedra(x - 74, y, 148, 20); luzir(x, y - 118, 170, FRIO, 0.8); c.fillStyle = '#d2a64f'; c.beginPath(); c.ellipse(x, y - 122, 74, 104, 0, 0, TAU); c.fill(); const g = c.createLinearGradient(x - 60, 0, x + 60, 0); g.addColorStop(0, '#7fb2e0'); g.addColorStop(1, '#21406e'); c.fillStyle = g; c.beginPath(); c.ellipse(x, y - 122, 62, 92, 0, 0, TAU); c.fill();
        c.save(); c.clip(); figura('guerreiro', x, y - 38, 150, 0.08); c.fillStyle = 'rgba(255,255,255,.16)'; const d = (t * 50) % 340 - 170; pol(x + d, y - 230, x + d + 30, y - 230, x + d - 30, y - 10, x + d - 60, y - 10); c.restore();
      },
      salao(x, y) {
        pedra(x - 140, y, 46, 210); pedra(x + 94, y, 46, 210); ameias(x - 140, y - 210, 46, 3); ameias(x + 94, y - 210, 46, 3); pedra(x - 94, y, 188, 150); telhado(x - 94, y - 150, 188, 78); luzir(x, y - 34, 110); janela(x, y, 48, 78, '#ffc56b'); c.fillStyle = escuro; c.fillRect(x - 1, y - 88, 2, 88);
        flamula(x - 74, y - 140, 30, 84); flamula(x - 15, y - 146, 30, 48, '#2e6aa8', '#1f4a78'); flamula(x + 44, y - 140, 30, 84, '#3c8a56', '#28603b'); mastro(x - 117, y - 224, 54); mastro(x + 117, y - 224, 54);
      },
      monolito(x, y) {
        pedra(x - 80, y, 160, 18); luzir(x, y - 130, 170, QUENTE, 0.8); c.fillStyle = '#0b0508'; c.beginPath(); c.roundRect(x - 58, y - 228, 116, 212, 16); c.fill(); c.fillStyle = borda; c.fillRect(x + 55, y - 210, 3, 176);
        const g = c.createLinearGradient(0, y - 214, 0, y - 40); g.addColorStop(0, '#3a1220'); g.addColorStop(1, '#d9572b'); c.fillStyle = g; c.beginPath(); c.roundRect(x - 49, y - 214, 98, 180, 7); c.fill(); escudo(x, y - 142, 28); c.fillStyle = '#ffd36e'; c.beginPath(); c.roundRect(x - 34, y - 76, 68, 20, 6); c.fill(); c.fillStyle = '#ffffff55'; c.beginPath(); c.arc(x, y - 25, 4, 0, TAU); c.fill();
      },
      forja(x, y) { pedra(x - 88, y, 176, 24); pedra(x - 54, y - 24, 108, 20); c.fillStyle = escuro; pol(x - 74, y - 108, x + 74, y - 108, x + 42, y - 44, x - 42, y - 44); c.fillStyle = borda; c.fillRect(x - 78, y - 114, 156, 7); chama(x - 32, y - 110, 58, 1); chama(x + 32, y - 110, 58, 3); chama(x, y - 108, 92, 2); },
      duelo(x, y) { pedra(x - 124, y, 248, 20); pedra(x - 104, y - 20, 208, 14); figura('guerreiro', x - 60, y - 30, 144, 0.35); figura('ladino', x + 62, y - 30, 140, 0.35, true); mastro(x - 116, y - 20, 170); mastro(x + 112, y - 20, 170, '#2e6aa8'); },
      trofeu(x, y) {
        pedra(x - 88, y, 176, 24); pedra(x - 58, y - 24, 116, 24); luzir(x, y - 136, 190); c.fillStyle = '#c9953a'; pol(x - 34, y - 48, x + 34, y - 48, x + 10, y - 66, x + 8, y - 96, x - 8, y - 96, x - 10, y - 66);
        c.strokeStyle = '#c9953a'; c.lineWidth = 9; c.beginPath(); c.arc(x - 46, y - 164, 23, 0.5, TAU - 0.9); c.stroke(); c.beginPath(); c.arc(x + 46, y - 164, 23, Math.PI + 0.9, Math.PI - 0.5 + TAU); c.stroke();
        const g = c.createLinearGradient(x - 50, 0, x + 50, 0); g.addColorStop(0, '#a87428'); g.addColorStop(0.7, '#ffdc83'); g.addColorStop(1, '#fff4cf'); c.fillStyle = g; c.beginPath(); c.moveTo(x - 50, y - 200); c.quadraticCurveTo(x - 46, y - 104, x, y - 92); c.quadraticCurveTo(x + 46, y - 104, x + 50, y - 200); c.closePath(); c.fill(); c.fillStyle = '#8b5e1e'; c.beginPath(); c.ellipse(x, y - 200, 50, 9, 0, 0, TAU); c.fill();
      },
      placares(x, y) { // geral em ouro, temporada em gelo
        [[-62, 214, '#ffd36e', QUENTE], [62, 172, '#a9ecff', FRIO]].forEach(([d, h, k, g], i) => {
          luzir(x + d, y - h * 0.6, 120, g, 0.6); c.fillStyle = escuro; c.fillRect(x + d - 50, y - h, 100, h); c.fillStyle = borda; c.fillRect(x + d + 46, y - h, 4, h); c.fillStyle = k; c.fillRect(x + d - 50, y - h, 100, 5);
          const b = y - h - 6; pol(x + d - 20, b, x + d - 25, b - 26, x + d - 10, b - 14, x + d, b - 32, x + d + 10, b - 14, x + d + 25, b - 26, x + d + 20, b);
          for (let n = 0; n < 5; n++) { c.globalAlpha = 1 - n * 0.16; c.fillStyle = k; c.beginPath(); c.arc(x + d - 32, y - h + 30 + n * 26, 6, 0, TAU); c.fill(); c.fillRect(x + d - 18, y - h + 25 + n * 26, 52 - n * (i ? 8 : 6), 10); } c.globalAlpha = 1;
        });
      },
      escadaria(x, y) { // degraus que sobem até sumir no céu
        for (let i = 11; i >= 0; i--) {
          const a = x - 104 + i * 19, b = y - 14 - i * 29 - (i > 2 ? Math.sin(t * 1.2 + i) * 4 : 0), w = 74 - i * 3; c.globalAlpha = Math.max(0.12, 1 - i * 0.075);
          c.fillStyle = base; pol(a, b, a + w, b, a + w - 10, b + 15, a + 10, b + 15); c.fillStyle = '#ffe7a3'; c.fillRect(a, b - 3, w, 4);
        }
        c.globalAlpha = 1; luzir(x + 122, y - 356, 90, QUENTE, 0.9); c.fillStyle = '#fff4cf'; const s = 13 + Math.sin(t * 2) * 2; pol(x + 122, y - 356 - s * 1.7, x + 122 + s * 0.4, y - 356 - s * 0.4, x + 122 + s * 1.3, y - 356, x + 122 + s * 0.4, y - 356 + s * 0.4, x + 122, y - 356 + s * 1.7, x + 122 - s * 0.4, y - 356 + s * 0.4, x + 122 - s * 1.3, y - 356, x + 122 - s * 0.4, y - 356 - s * 0.4);
      },
      estatuas(x, y) { [['guerreiro', -72, false], ['mago', 72, true]].forEach(([n, d, v], i) => { pedra(x + d - 50, y, 100, 36); figura(n, x + d, y - 32, 186, 0.72, v, i ? VERDE : QUENTE); }); },
      farol(x, y) { c.fillStyle = base; pol(x - 130, y, x - 64, y - 46, x + 58, y - 50, x + 126, y); for (let i = 0; i < 6; i++) { c.save(); c.translate(x, y - 52); c.rotate(-1.15 + i * 0.46); c.fillStyle = i % 2 ? '#4a2f24' : '#67432f'; c.fillRect(-7, -84, 14, 94); c.restore(); } chama(x - 24, y - 78, 90, 1); chama(x + 26, y - 78, 84, 4); chama(x, y - 84, 146, 2); }
    };

    const andaime = (x, y, w, h) => {
      c.strokeStyle = '#b98a5a'; c.lineWidth = 5; c.beginPath();
      [x - w, x + w].forEach(a => { c.moveTo(a, y); c.lineTo(a, y - h); }); [0.4, 0.8].forEach(u => { c.moveTo(x - w - 12, y - h * u); c.lineTo(x - w + 28, y - h * u); c.moveTo(x + w - 28, y - h * u); c.lineTo(x + w + 12, y - h * u); });
      c.stroke(); c.lineWidth = 2.5; c.beginPath(); c.moveTo(x - w, y); c.lineTo(x - w + 28, y - h * 0.4); c.moveTo(x + w, y); c.lineTo(x + w - 28, y - h * 0.4); c.stroke();
    };
    const pira = (x, y, status) => {
      if (status === 'agora') { c.save(); c.translate(x, y - 5); [-0.4, 0.4].forEach(a => { c.save(); c.rotate(a); c.fillStyle = '#5b3a2a'; c.fillRect(-20, -4, 40, 8); c.restore(); }); c.restore(); chama(x, y - 8, 30, x); return; }
      c.fillStyle = escuro; c.fillRect(x - 3, y - 58, 6, 58); pol(x - 15, y - 72, x + 15, y - 72, x + 7, y - 56, x - 7, y - 56); c.fillStyle = borda; c.fillRect(x - 16, y - 74, 32, 3);
      if (status === 'feito') chama(x, y - 72, 30, x);
    };

    /* ---------- camadas de fundo ---------- */
    const serra = (par, topo, amp, k, seed, dente) => {
      const passo = 26, desl = api.cam * par, ini = Math.floor((desl - ancora / Z) / passo) - 1, fim = ini + W / Z / passo + 3;
      c.fillStyle = k; c.beginPath(); c.moveTo((ini * passo - desl), 400);
      for (let i = ini; i <= fim; i++) {
        const x = i * passo; let h = Math.sin(x / 310 + seed) * 0.5 + Math.sin(x / 137 + seed * 2.3) * 0.3 + Math.sin(x / 61 + seed) * 0.12;
        if (dente) h += (acaso(i + seed) - 0.5) * dente;
        c.lineTo(x - desl, -topo - h * amp);
      }
      c.lineTo(fim * passo - desl, 400); c.fill();
    };
    const nevoa = (y, h, k, o) => { const g = c.createLinearGradient(0, y - h, 0, y); g.addColorStop(0, cor(k, 0)); g.addColorStop(1, cor(k, o)); c.fillStyle = g; c.fillRect(-ancora / Z, y - h, W / Z, h); };

    const ENFEITES = {
      cidadela(x, y, r, s) { if (r < 0.45) { const w = 60 * s; pedra(x, y, w, 190 * s); ameias(x, y - 190 * s, w, 3); if (r < 0.2) telhado(x, y - 190 * s, w, 80 * s); janela(x + w / 2, y - 120 * s, 10 * s, 24 * s, '#ffd58a'); } else { c.fillStyle = escuro; for (let i = 0; i < 3; i++) { c.beginPath(); c.ellipse(x + i * 34 * s, y - (54 + acaso(r * 99 + i) * 30) * s, 15 * s, 74 * s, 0, 0, TAU); c.fill(); } } },
      portao(x, y, r, s) { if (r < 0.5) { arco(x, y, 66 * s, 170 * s, 16 * s); if (r < 0.25) arco(x + 100 * s, y, 66 * s, 130 * s, 16 * s); } else { pedra(x, y, 130 * s, 96 * s); ameias(x, y - 96 * s, 130 * s, 5); c.fillStyle = '#ffb35c'; c.fillRect(x + 60 * s, y - 60 * s, 7 * s, 18 * s); } },
      selvagens(x, y, r, s) {
        c.strokeStyle = base; c.lineCap = 'round'; const ramo = (a, b, ang, l, w, n) => { const e = a + Math.cos(ang) * l, f = b + Math.sin(ang) * l; c.lineWidth = w; c.beginPath(); c.moveTo(a, b); c.quadraticCurveTo((a + e) / 2 + l * 0.12, (b + f) / 2, e, f); c.stroke(); if (n) { ramo(e, f, ang - 0.35 - r * 0.4, l * 0.72, w * 0.62, n - 1); ramo(e, f, ang + 0.55, l * 0.62, w * 0.55, n - 1); } };
        ramo(x, y + 6, -1.57 + (r - 0.5) * 0.3, (72 + r * 40) * s, 20 * s, 3); if (r > 0.6) { c.fillStyle = '#a7f5c6'; c.beginPath(); c.arc(x + 40 * s + Math.sin(t + r * 9) * 16, y - 60 * s + Math.cos(t * 0.8 + r * 7) * 12, 3.4, 0, TAU); c.fill(); }
      },
      cidade(x, y, r, s) { const h = (90 + r * 110) * s, w = (58 + r * 26) * s; pedra(x, y, w, h); telhado(x, y - h, w, (54 + r * 70) * s); for (let i = 0; i < 3; i++) if (acaso(r * 50 + i) > 0.3) janela(x + w * (i % 2 ? 0.68 : 0.32), y - h * (0.24 + i * 0.25), 10 * s, 17 * s); pedra(x + w + 4 * s, y, w * 0.8, h * 0.6); telhado(x + w + 4 * s, y - h * 0.6, w * 0.8, 44 * s); },
      obsidiana(x, y, r, s) { if (r < 0.4) { const w = 74 * s; pedra(x, y, w, 210 * s); ameias(x - 6 * s, y - 210 * s, w + 12 * s, 4); c.fillStyle = '#ff8a45'; c.fillRect(x + w / 2 - 4 * s, y - 165 * s, 7 * s, 36 * s); } else { for (let i = 0; i < 3; i++) { const h = (80 + acaso(r * 77 + i) * 130) * s, a = x + i * 36 * s; c.fillStyle = base; pol(a, y + 10, a + 26 * s, y - h, a + 50 * s, y + 10); c.fillStyle = borda; pol(a + 26 * s, y - h, a + 50 * s, y + 10, a + 42 * s, y + 10); } } },
      picos(x, y, r, s) { if (r < 0.55) { for (let i = 0; i < 3; i++) { c.fillStyle = base; pol(x - (56 - i * 12) * s, y - i * 44 * s + 6, x, y - (112 + i * 44) * s, x + (56 - i * 12) * s, y - i * 44 * s + 6); c.fillStyle = 'rgba(255,255,255,.72)'; pol(x, y - (112 + i * 44) * s, x + (56 - i * 12) * s, y - i * 44 * s + 6, x + 12 * s, y - (40 + i * 44) * s); } } else { [[0, 150], [28, 96], [-26, 76]].forEach(([d, h]) => { c.fillStyle = 'rgba(170,228,240,.75)'; pol(x + (d - 15) * s, y, x + (d - 9) * s, y - h * 0.8 * s, x + d * s, y - h * s, x + (d + 15) * s, y); c.fillStyle = 'rgba(255,255,255,.75)'; pol(x + d * s, y - h * s, x + (d + 15) * s, y, x + (d + 4) * s, y); }); } }
    };
    const enfeites = (par, passo, y, k, kb, ke, s, seed) => {
      const desl = api.cam * par, meia = W / Z; base = cor(k); borda = cor(kb); escuro = cor(ke);
      for (let i = Math.floor((desl - ancora / Z - 260) / passo); i * passo - desl < meia + 60; i++) {
        const x = i * passo + acaso(i + seed) * passo * 0.5, mundo = x / par; if (mundo < -900 || mundo > largura + 900) continue;
        const sz = s * (0.8 + acaso(i * 3 + seed) * 0.5); ENFEITES[regiaoEm(mundo).bioma](x - desl, y, acaso(i * 7 + seed), sz);
      }
    };

    const api = {
      cam: 0, aoCarregar: null,
      medir(w, h, baixo, estreito) {
        const d = Math.min(2, window.devicePixelRatio || 1); W = w; H = h; tela.width = w * d; tela.height = h * d; this.d = d;
        Z = limita(Math.min(h / 820, w / 580), 0.56, 1.5); chaoY = h - baixo - limita(h * 0.07, 34, 76); ancora = estreito ? w * 0.3 : w * 0.33;
      },
      mundoEm(px) { return (px - ancora) / Z + this.cam; },
      quadro(est, dt) {
        t += dt; P = paletaEm(this.cam);
        cavaleiro.avancar(Math.abs(est.x - (this.ux ?? est.x)), Math.abs(est.v), dt || 0.016); this.ux = est.x;
        c.setTransform(this.d, 0, 0, this.d, 0, 0);
        const g = c.createLinearGradient(0, 0, 0, chaoY); g.addColorStop(0, cor(P.topo)); g.addColorStop(0.52, cor(P.meio)); g.addColorStop(0.92, cor(P.hor)); c.fillStyle = g; c.fillRect(0, 0, W, H);

        // estrelas: só aparecem quando o céu está escuro
        const noite = limita(1 - (P.topo[0] + P.topo[1] + P.topo[2]) / 210, 0, 1);
        if (noite > 0.05) { c.fillStyle = '#fff'; for (let i = 0; i < 90; i++) { c.globalAlpha = noite * (0.25 + acaso(i + 9) * 0.6) * (0.75 + Math.sin(t * 1.3 + i) * 0.25); const s = acaso(i * 5) > 0.9 ? 2.4 : 1.3; c.fillRect((acaso(i) * W * 1.1 - this.cam * 0.006 % W + W) % W, acaso(i + 400) * chaoY * 0.55, s, s); } c.globalAlpha = 1; }
        const reg = regiaoEm(this.cam);
        if (reg.bioma === 'picos') { // aurora
          const f = limita(Math.min(this.cam - reg.ini, 500) / 500, 0, 1); [['120,255,214', 0], ['150,190,255', 2]].forEach(([k, s]) => { for (let i = 0; i < 100; i++) { const x = i / 100 * W, y = chaoY * (0.2 + s * 0.05) + Math.sin(i * 0.09 + t * 0.3 + s) * 34, h = 170 + Math.sin(i * 0.23 + t * 0.5 + s) * 46, q = c.createLinearGradient(0, y - h, 0, y); q.addColorStop(0, `rgba(${k},0)`); q.addColorStop(0.72, `rgba(${k},${0.24 * f})`); q.addColorStop(1, `rgba(${k},0)`); c.fillStyle = q; c.fillRect(x, y - h, W / 100 + 0.5, h); } });
        }
        // sol ou lua
        const lx = W * (W < 760 ? 0.78 : 0.55) - (this.cam / largura - 0.5) * W * 0.12, ly = chaoY * (W < 760 ? 0.6 : 0.42), lr = limita(Math.min(W, H) * 0.085, 34, 76);
        const hl = c.createRadialGradient(lx, ly, lr * 0.8, lx, ly, lr * 5); hl.addColorStop(0, cor(P.lua, 0.42)); hl.addColorStop(1, cor(P.lua, 0)); c.fillStyle = hl; c.fillRect(0, 0, W, chaoY);
        c.fillStyle = cor(P.lua); c.beginPath(); c.arc(lx, ly, lr, 0, TAU); c.fill(); c.fillStyle = cor(mix(P.lua, P.hor, 0.5), 0.5); [[-0.3, -0.2, 0.2], [0.25, 0.3, 0.15], [0.3, -0.35, 0.1]].forEach(([a, b, r]) => { c.beginPath(); c.arc(lx + a * lr, ly + b * lr, r * lr, 0, TAU); c.fill(); });
        // nuvens
        for (let i = 0; i < 7; i++) { const w = 200 + acaso(i) * 260, x = ((acaso(i + 20) * (W + 700) - this.cam * 0.03 + t * 5) % (W + 700) + W + 700) % (W + 700) - 500, y = chaoY * (0.14 + acaso(i + 40) * 0.46); c.fillStyle = cor(mix(P.meio, P.hor, 0.4 + acaso(i) * 0.4), 0.34); c.beginPath(); c.ellipse(x + w / 2, y, w / 2, 9, 0, 0, TAU); c.ellipse(x + w * 0.62, y - 8, w * 0.26, 11, 0, 0, TAU); c.ellipse(x + w * 0.36, y + 7, w * 0.3, 6, 0, 0, TAU); c.fill(); }

        c.save(); c.translate(ancora, chaoY); c.scale(Z, Z);
        const pico = reg.bioma === 'picos' || reg.bioma === 'obsidiana';
        serra(0.07, 205, 120, cor(mix(P.longe, P.hor, 0.45)), 2, 0.35); nevoa(-60, 230, P.hor, 0.55);
        serra(0.14, 130, 84, cor(P.longe), 5, 0.16); nevoa(-20, 170, P.hor, 0.5);
        enfeites(0.3, 210, -74, mix(P.serra, P.longe, 0.35), mix(P.serra, P.luz, 0.42), mix(P.serra, P.longe, 0.1), 0.92, 3);
        serra(0.3, 76, 34, cor(P.serra), 1, pico ? 0.2 : 0); nevoa(0, 130, P.hor, 0.34);
        enfeites(0.6, 400, -20, P.mata, mix(P.mata, P.luz, 0.3), mix(P.mata, P.chao, 0.4), 0.95, 17);
        serra(0.6, 26, 16, cor(P.mata), 8, 0); nevoa(20, 80, P.meio, 0.32);

        /* mundo em escala 1 */
        c.translate(-this.cam, 0);
        const xe = this.cam - ancora / Z, xd = xe + W / Z;
        const pedraK = mix(P.mata, P.longe, 0.55); const pedras = () => { base = cor(pedraK); borda = cor(mix(pedraK, P.luz, 0.62)); escuro = cor(mix(P.mata, P.chao, 0.5)); };
        pedras();
        regioes.slice(1).forEach(r => { const x = r.ini; if (x < xe - 300 || x > xd + 300) return; const y = solo(x) + 8; pedra(x - 150, y, 54, 300); pedra(x + 96, y, 54, 300); ameias(x - 156, y - 300, 66, 3); ameias(x + 90, y - 300, 66, 3); c.fillStyle = base; c.beginPath(); c.moveTo(x - 98, y - 226); c.quadraticCurveTo(x, y - 330, x + 98, y - 226); c.lineTo(x + 98, y - 284); c.lineTo(x - 98, y - 284); c.fill(); c.fillRect(x - 98, y - 300, 196, 34); c.fillStyle = borda; c.fillRect(x - 98, y - 300, 196, 5); flamula(x - 140, y - 250, 34, 110); flamula(x + 106, y - 250, 34, 110); chama(x - 123, y - 326, 24, 1); chama(x + 123, y - 326, 24, 2); });
        marcos.forEach(m => { if (m.x < xe - 330 || m.x > xd + 330) return; const y = solo(m.x) + 6; c.save(); if (m.status === 'agora') andaime(m.x, y, 112, 196); pedras(); MARCOS[m.marco](m.x, y); pedras(); pira(m.x + 192, solo(m.x + 192) + 4, m.status); c.restore(); });

        // chão
        c.beginPath(); c.moveTo(xe - 20, 500); for (let x = xe - 20; x <= xd + 20; x += 18) c.lineTo(x, solo(x)); c.lineTo(xd + 20, 500); c.closePath(); const cg = c.createLinearGradient(0, -10, 0, 130); cg.addColorStop(0, cor(mix(P.chao, P.luz, 0.13))); cg.addColorStop(1, cor(P.chao)); c.fillStyle = cg; c.fill();
        c.strokeStyle = cor(P.luz, 0.75); c.lineWidth = 2.5; c.beginPath(); for (let x = xe - 20; x <= xd + 20; x += 18) c.lineTo(x, solo(x)); c.stroke();
        for (let i = Math.floor(xe / 46); i < xd / 46; i++) { const x = i * 46 + acaso(i) * 30; c.fillStyle = cor(mix(P.chao, P.luz, 0.22 + acaso(i + 3) * 0.12)); c.beginPath(); c.ellipse(x, solo(x) + 16 + acaso(i + 1) * 26, 9 + acaso(i + 2) * 13, 3.4, 0, 0, TAU); c.fill(); }

        // cavaleiro
        const y = solo(est.x), inc = Math.atan((solo(est.x + 40) - solo(est.x - 40)) / 80);
        if (Math.abs(est.v) > 260 && dt && poeira.length < 60) poeira.push({ x: est.x - est.dir * 50, y: y - 2, vx: -est.dir * (20 + Math.random() * 50), vy: -18 - Math.random() * 34, v: 0, r: 5 + Math.random() * 8 });
        for (let i = poeira.length - 1; i >= 0; i--) { const p = poeira[i]; p.v += dt * 1.5; if (p.v >= 1) { poeira.splice(i, 1); continue; } p.x += p.vx * dt; p.y += p.vy * dt; c.fillStyle = cor(mix(P.chao, P.luz, 0.45), (1 - p.v) * 0.35); c.beginPath(); c.arc(p.x, p.y, p.r * (0.6 + p.v * 1.6), 0, TAU); c.fill(); }
        c.save(); c.translate(est.x, y); c.rotate(inc); c.scale(est.dir, 1); cavaleiro.desenhar(c, Math.abs(est.v), t, QUENTE); c.restore();

        // capim em primeiro plano
        const neve = reg.bioma === 'picos'; c.fillStyle = neve ? cor(mix(P.chao, P.luz, 0.4)) : cor(mix(P.chao, [0, 0, 0], 0.35));
        const df = this.cam * 0.32; for (let i = Math.floor((xe + df) / 58) - 1; i < (xd + df) / 58 + 1; i++) { const x = i * 58 - df + acaso(i) * 40, h = 16 + acaso(i + 7) * 26, v = Math.sin(t * 1.6 + i) * 4; if (neve) { c.beginPath(); c.ellipse(x, 66, 64, h * 0.6, 0, Math.PI, TAU); c.fill(); } else for (let k = -2; k <= 2; k++) pol(x + k * 6 - 3, 74, x + k * 11 + v, 66 - h + Math.abs(k) * 7, x + k * 6 + 3, 74); }
        c.fillRect(xe - 5, 66, W / Z + 10, 400);
        c.restore();

        // brasas, neve ou vaga-lumes no ar
        const k = { obsidiana: '#ff9a55', portao: '#ffb769', picos: '#ffffff', selvagens: '#b6ffd2' }[reg.bioma];
        if (k) { c.fillStyle = k; const cai = reg.bioma === 'picos'; for (let i = 0; i < 46; i++) { const u = (acaso(i + 60) + t * (0.03 + acaso(i) * 0.05)) % 1, x = ((acaso(i + 80) * W + Math.sin(t * 0.7 + i) * 26 - this.cam * 0.5 * Z) % W + W) % W; c.globalAlpha = Math.sin(u * Math.PI) * 0.8; const s = 1 + acaso(i + 5) * 1.8; c.beginPath(); c.arc(x, (cai ? u : 1 - u) * chaoY, s, 0, TAU); c.fill(); } c.globalAlpha = 1; }
      }
    };
    return api;
  };
})();
