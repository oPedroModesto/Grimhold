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

    /* ---------- cenário pintado ---------- */
    // Peças neutras renderizadas em 3D; aqui cada uma recebe a luz e a neblina da sua terra, uma vez só.
    const PX = 1.8; // pixels da arte por unidade do mundo
    const folhas = {};
    ['fundo', 'marcos', 'ceu', 'chao', 'chaoneve', 'serra0', 'serra1'].forEach(n => { const i = new Image(); i.onload = () => { folhas[n] = i; api.aoCarregar && api.aoCarregar(); }; i.src = `mundo/arte/${n}.webp`; });
    const tintas = {};
    const tingir = (chave, folha, r, luz, nevoa, forca, esc = 1, acesas = false) => { // r: recorte [x, y, l, a]
      if (tintas[chave]) return tintas[chave]; const im = folhas[folha]; if (!im) return null;
      const [x, y, l, a] = r || [0, 0, im.width, im.height], k = document.createElement('canvas'); k.width = Math.max(1, l * esc | 0); k.height = Math.max(1, a * esc | 0);
      const q = k.getContext('2d'), peca = (q2 = q) => q2.drawImage(im, x, y, l, a, 0, 0, k.width, k.height); q.imageSmoothingQuality = 'high'; peca();
      let fogo = null;
      if (acesas) try { // janelas e lava não perdem o brilho na sombra
        const l2 = document.createElement('canvas'); l2.width = k.width; l2.height = k.height; const q2 = l2.getContext('2d', { willReadFrequently: true }); peca(q2);
        fogo = q2.getImageData(0, 0, k.width, k.height); const d = fogo.data; for (let i = 0; i < d.length; i += 4) if (!(d[i] > 205 && d[i + 1] > 95 && d[i + 1] < 200 && d[i + 2] < 115 && d[i] - d[i + 2] > 130)) d[i + 3] = 0;
      } catch (e) { fogo = null; }
      q.globalCompositeOperation = 'multiply'; q.fillStyle = cor(luz); q.fillRect(0, 0, k.width, k.height);
      q.globalCompositeOperation = 'destination-in'; peca();
      if (forca) { q.globalCompositeOperation = 'source-atop'; const g = q.createLinearGradient(0, 0, 0, k.height); g.addColorStop(0, cor(nevoa, forca * 0.72)); g.addColorStop(1, cor(nevoa, Math.min(1, forca * 1.35))); q.fillStyle = g; q.fillRect(0, 0, k.width, k.height); }
      if (fogo) { const f = document.createElement('canvas'); f.width = k.width; f.height = k.height; f.getContext('2d').putImageData(fogo, 0, 0); q.globalCompositeOperation = 'source-over'; q.globalAlpha = forca > 0.4 ? 0.7 : 1; q.drawImage(f, 0, 0); }
      return tintas[chave] = k;
    };
    const claro = (k, f) => mix(k, [255, 255, 255], f);
    // camada 0: marcos | 1: fundo perto | 2: fundo longe
    const peca = (nome, x, y, s = 1, camada = 0, r = regiaoEm(x)) => {
      const m = PECAS[nome], b = tom(r), folha = /\d$/.test(nome) ? 'fundo' : 'marcos', esc = camada ? 0.62 : 1;
      const k = tingir(nome + r.bioma + camada, folha, m, ...[[claro(b.luz, 0.45), b.mata, 0.06], [claro(mix(b.serra, b.luz, 0.5), 0.12), mix(b.serra, b.mata, 0.35), 0.30], [claro(mix(b.serra, b.luz, 0.5), 0.2), mix(b.longe, b.serra, 0.35), 0.60]][camada], esc, true);
      if (k) c.drawImage(k, x - m[4] / PX * s, y - m[5] / PX * s, m[2] / PX * s, m[3] / PX * s);
    };
    // Em volta da divisa, mistura as duas terras.
    const misturar = (x, desenho) => {
      const r = regiaoEm(x), i = regioes.indexOf(r), F = 420; let o = null, k = 0;
      if (r.fim - x < F && regioes[i + 1]) { o = regioes[i + 1]; k = (1 - (r.fim - x) / F) / 2; } else if (x - r.ini < F && i > 0) { o = regioes[i - 1]; k = (1 - (x - r.ini) / F) / 2; }
      desenho(r); if (o && k > 0.01) { const a = c.globalAlpha; c.globalAlpha = a * k; desenho(o); c.globalAlpha = a; }
    };
    const faixa = (par, folha, camada, l, a, y) => misturar(api.cam, r => {
      const b = tom(r), k = tingir(folha + camada + r.bioma, folha, null, ...[[claro(mix(b.longe, b.luz, 0.35), 0.3), mix(b.longe, b.hor, 0.42), 0.62], [claro(mix(b.longe, b.luz, 0.3), 0.1), b.longe, 0.55], [mix(b.serra, b.luz, 0.45), b.serra, 0.55]][camada]); if (!k) return;
      const meio = W / Z, desl = api.cam * par + camada * 517; for (let i = Math.floor((desl - ancora / Z) / l); i * l - desl < meio; i++) c.drawImage(k, i * l - desl, y - a, l + 0.6, a);
    });
    const terreno = (xe, xd) => { // calçamento que acompanha as ondas do caminho
      const S = 64, T = 1024;
      for (let i = Math.floor(xe / S) - 1; i * S < xd; i++) {
        const x = i * S, y = solo(x), y2 = solo(x + S);
        misturar(x + S / 2, r => {
          const b = tom(r), gelo = r.bioma === 'picos', n = gelo ? 'chaoneve' : 'chao', k = tingir(n + r.bioma, n, null, gelo ? [214, 232, 246] : claro(mix(b.luz, b.serra, 0.35), 0.12), b.chao, gelo ? 0.06 : 0.2); if (!k) return;
          c.save(); c.transform(1, (y2 - y) / S, 0, 1, x, y); c.drawImage(k, ((x % T + T) % T) * 2, 0, S * 2, 350, 0, -46, S + 0.7, 175); c.restore();
        });
      }
    };
    const SOMBRA = (() => { const k = document.createElement('canvas'); k.width = 128; k.height = 32; const x = k.getContext('2d'); x.scale(1, 0.25); const g = x.createRadialGradient(64, 64, 0, 64, 64, 64); g.addColorStop(0, 'rgba(5,3,10,.62)'); g.addColorStop(0.55, 'rgba(5,3,10,.4)'); g.addColorStop(1, 'rgba(5,3,10,0)'); x.fillStyle = g; x.fillRect(0, 0, 128, 128); return k; })();
    const sombra = (x, y, l) => c.drawImage(SOMBRA, x - l / 2, y - l * 0.055, l, l * 0.13);

    /* ---------- formas ---------- */
    const pol = (...p) => { c.beginPath(); c.moveTo(p[0], p[1]); for (let i = 2; i < p.length; i += 2) c.lineTo(p[i], p[i + 1]); c.closePath(); c.fill(); };
    const luzir = (x, y, r, g = QUENTE, f = 1) => { c.globalCompositeOperation = 'lighter'; c.globalAlpha = f; c.drawImage(g, x - r, y - r, r * 2, r * 2); c.globalAlpha = 1; c.globalCompositeOperation = 'source-over'; };
    const BRASA = [brilho(255, 238, 170), brilho(255, 160, 50), brilho(235, 70, 25)];
    const chama = (x, y, s, sem = 0) => { // línguas de fogo feitas de brasas que sobem e encolhem
      luzir(x, y - s * 0.5, Math.min(s * 4.2, 210) * (1 + Math.sin(t * 9 + sem) * 0.07), QUENTE, s > 50 ? 0.45 : 0.85);
      const n = 18, grande = s > 50;
      for (let i = 0; i < n; i++) {
        const u = (t * (0.9 + acaso(i + sem) * 0.7) + i / n) % 1, v = 1 - u, r = s * (0.40 * v + 0.05) * (0.8 + acaso(i * 3 + sem) * 0.5);
        const a = x + (acaso(i * 7 + sem) - 0.5) * s * 0.52 * v + Math.sin(t * 6 + u * 7 + sem) * s * 0.09 * u, b = y - u * s * (1.05 + acaso(i * 5) * 0.45);
        c.globalAlpha = Math.min(1, u * 9) * v * 0.95; c.globalCompositeOperation = grande && u > 0.12 ? 'source-over' : 'lighter'; c.drawImage(BRASA[u < (grande ? 0.24 : 0.28) ? 0 : u < 0.68 ? 1 : 2], a - r, b - r * 1.35, r * 2, r * 2.7);
      }
      c.globalAlpha = 1; c.globalCompositeOperation = 'source-over';
    };
    const mastro = (x, y, h, k) => { c.fillStyle = '#3a2820'; c.fillRect(x - 2, y - h, 4, h); const o = Math.sin(t * 3 + x) * 5; c.fillStyle = k || '#a8232d'; pol(x + 2, y - h, x + 46, y - h + 8 + o, x + 34, y - h + 15 + o, x + 46, y - h + 24 + o, x + 2, y - h + 28); };
    const figura = (nome, x, y, h, forca = 0.5, vira = false, aura) => {
      const im = arte(nome, forca); if (aura) luzir(x, y - h * 0.5, h * 0.75, aura, 0.5); if (!im) return;
      const w = h * im.width / im.height; c.save(); c.translate(x, y); if (vira) c.scale(-1, 1); c.drawImage(im, -w / 2, -h, w, h); c.restore();
    };

    /* ---------- marcos ---------- */
    const MARCOS = {
      arena(x, y) { mastro(x - 92, y - 192, 66); mastro(x + 62, y - 192, 66); peca('arena', x, y); luzir(x, y - 60, 130, QUENTE, 0.35); },
      podio(x, y) {
        peca('podio', x, y); figura('ladino', x - 64, y - 48, 104, 0.12); figura('mago', x + 60, y - 34, 104, 0.12); figura('guerreiro', x - 2, y - 82, 122, 0.05, false, QUENTE);
        c.fillStyle = '#e9b64c'; pol(x - 16, y - 212, x - 20, y - 232, x - 8, y - 222, x, y - 238, x + 8, y - 222, x + 20, y - 232, x + 16, y - 212);
      },
      guarda(x, y) { luzir(x, y - 130, 170, FRIO, 0.8); peca('podio', x, y); figura('guerreiro', x - 2, y - 82, 138, 0.08, false, FRIO); },
      selo(x, y) { luzir(x, y - 90, 130, FRIO, 0.6); peca('bau', x, y, 0.8); figura('guerreiro', x - 128, y + 4, 128, 0.2); figura('guerreiro', x + 128, y + 4, 128, 0.2, true); },
      vigia(x, y) { luzir(x, y - 130, 180, FRIO, 0.8); peca('monolito', x, y); figura('mago', x - 116, y + 4, 122, 0.2); figura('ladino', x + 116, y + 4, 120, 0.2, true); },
      mercado(x, y) { peca('mercado', x, y); luzir(x - 82, y - 124, 100, QUENTE, 0.9); luzir(x, y - 70, 90, QUENTE, 0.4); },
      bau(x, y) {
        luzir(x, y - 100, 160); peca('bau', x, y); luzir(x, y - 104, 90, QUENTE, 0.7);
        for (let i = 0; i < 6; i++) { const u = (t * 0.35 + i / 6) % 1, a = x - 46 + acaso(i + 4) * 92; c.globalAlpha = Math.sin(u * Math.PI); c.fillStyle = '#fff0b0'; pol(a, y - 116 - u * 90, a + 2, y - 109 - u * 90, a + 7, y - 107 - u * 90, a + 2, y - 105 - u * 90, a, y - 98 - u * 90, a - 2, y - 105 - u * 90, a - 7, y - 107 - u * 90, a - 2, y - 109 - u * 90); c.globalAlpha = 1; }
      },
      armario(x, y) { peca('armario', x, y); luzir(x, y - 120, 120, QUENTE, 0.35); },
      ampulheta(x, y) { luzir(x, y - 125, 140, QUENTE, 0.5); peca('ampulheta', x, y); },
      brasao(x, y) { luzir(x, y - 150, 170, QUENTE, 0.8); peca('brasao', x, y); },
      pergaminho(x, y) { peca('pergaminho', x, y); },
      corvos(x, y) {
        peca('corvos', x, y); luzir(x - 10, y - 70, 60, QUENTE, 0.5);
        const corvo = (a, b, s, f) => { const z = Math.sin(t * 8 + f) * s * 0.55; c.fillStyle = '#17121c'; pol(a - s, b - z, a - s * 0.3, b - s * 0.22, a, b - s * 0.05, a + s * 0.3, b - s * 0.22, a + s, b - z, a + s * 0.15, b + s * 0.26, a - s * 0.15, b + s * 0.26); };
        for (let i = 0; i < 4; i++) { const u = t * (0.35 + i * 0.05) + i * 1.7; corvo(x + Math.cos(u) * (94 + i * 14), y - 200 - i * 24 + Math.sin(u * 1.4) * 18, 17, i); }
        const u = t * 0.35; c.fillStyle = '#efe3cc'; c.fillRect(x + Math.cos(u) * 94 - 7, y - 192 + Math.sin(u * 1.4) * 18, 14, 9);
      },
      degraus(x, y) { // pedras que sobem com a faixa de nível de cada zona
        peca('degraus', x, y); c.textAlign = 'center'; c.font = "600 28px 'Grenze Gotisch', Georgia, serif";
        [['10', 62], ['20', 112], ['30', 166]].forEach(([n, h], i) => { const a = x - 72 + i * 64, b = y - h + 47 + (1 - i) * 1; c.fillStyle = '#1c1210'; c.fillText(n, a + 1, b + 1.5); c.fillStyle = '#ffd36e'; c.fillText(n, a, b); });
        chama(x + 63, y - 172, 34, 3);
      },
      portais(x, y) {
        [['#8fd6a0', '#0f3b2c', 'selvagens'], ['#ff9a52', '#4a1414', 'obsidiana'], ['#d3f3fb', '#275a7c', 'picos']].forEach(([a, b, bio], i) => {
          const px = x + (i - 1) * 104, h = i === 1 ? 194 : 149, g = c.createLinearGradient(0, y - h, 0, y); g.addColorStop(0, b); g.addColorStop(0.8, a);
          c.save(); c.beginPath(); c.moveTo(px - 38, y - 5); c.lineTo(px - 38, y - h * 0.6); c.quadraticCurveTo(px - 36, y - h * 0.95, px, y - h - 4); c.quadraticCurveTo(px + 36, y - h * 0.95, px + 38, y - h * 0.6); c.lineTo(px + 38, y - 5); c.closePath(); c.clip(); c.fillStyle = g; c.fillRect(px - 40, y - h - 6, 80, h + 6);
          const r = { bioma: bio }; c.fillStyle = 'rgba(255,255,255,.8)'; c.beginPath(); c.arc(px + 12, y - h * 0.7, 8, 0, TAU); c.fill();
          const B = BIOMAS[bio], k = tingir('portal' + bio, 'serra0', [180 + i * 420, 0, 420, 380], claro(B.luz, 0.3), B.serra, 0.4, 0.5); if (k) c.drawImage(k, px - 62, y - 104, 124, 104);
          peca(bio + (i === 1 ? 1 : 0), px - 8, y - 2, 0.36, 1, r); c.restore();
        });
        peca('portais', x, y);
      },
      titan(x, y) { const r = Math.sin(t * 1.1) * 5; figura('solarius', x + 70, y + 26 + r, 430, 0.62, false, VERDE); c.fillStyle = 'rgba(6,18,18,.85)'; c.fillRect(x - 66, y - 442, 272, 13); c.fillStyle = '#c22f3b'; c.fillRect(x - 63, y - 439, 266, 7); },
      ninho(x, y) {
        luzir(x, y - 160, 100, VERDE); peca('ninho', x, y);
        [[102, 1.05, 0], [-86, 0.78, 2]].forEach(([d, s, f]) => { sombra(x + d + 8, y + 3, 90 * s); c.save(); c.translate(x + d, y + 4); c.scale(1, 1 + Math.sin(t * 2.2 + f) * 0.012); peca('raposa', 0, 0, s, 0, regiaoEm(x)); c.restore(); });
      },
      sino(x, y) {
        peca('sino', x, y); c.save(); c.translate(x, y - 192); c.rotate(Math.sin(t * 1.9) * 0.2); peca('sinoso', 0, 100, 1, 0, regiaoEm(x)); c.restore();
        c.strokeStyle = '#ffe3a0'; c.lineWidth = 2; for (let i = 0; i < 3; i++) { const u = (t * 0.4 + i / 3) % 1; c.globalAlpha = (1 - u) * 0.5; c.beginPath(); c.arc(x, y - 130, 70 + u * 90, -0.5, 0.5); c.stroke(); c.beginPath(); c.arc(x, y - 130, 70 + u * 90, Math.PI - 0.5, Math.PI + 0.5); c.stroke(); } c.globalAlpha = 1;
      },
      chefes(x, y) { peca('chefes', x, y); figura('fenrir', x - 108, y - 26, 118, 0.42, true); figura('ignis', x + 2, y - 40, 158, 0.42); figura('malakor', x + 110, y - 26, 150, 0.42); },
      taverna(x, y) {
        peca('taverna', x, y); luzir(x - 20, y - 50, 150, QUENTE, 0.7); luzir(x + 38, y - 88, 60);
        for (let i = 0; i < 3; i++) { const u = (t * 0.22 + i / 3) % 1; c.globalAlpha = Math.sin(u * Math.PI); c.fillStyle = '#efe3cc'; const a = x - 60 + i * 50, b = y - 200 - u * 60; c.beginPath(); c.ellipse(a, b, 20, 12, 0, 0, TAU); c.fill(); pol(a - 10, b + 8, a - 14, b + 20, a + 2, b + 10); c.fillStyle = '#39506f'; [-7, 0, 7].forEach(d => { c.beginPath(); c.arc(a + d, b, 2, 0, TAU); c.fill(); }); c.globalAlpha = 1; }
      },
      encruzilhada(x, y) { peca('encruzilhada', x, y); figura('mago', x - 80, y + 4, 116, 0.3); figura('guerreiro', x + 82, y + 4, 118, 0.3, true); chama(x, y - 210, 22); },
      espelho(x, y) {
        luzir(x, y - 130, 180, FRIO, 0.8); const g = c.createLinearGradient(x - 60, 0, x + 60, 0); g.addColorStop(0, '#7fb2e0'); g.addColorStop(1, '#21406e'); c.save(); c.fillStyle = g; c.beginPath(); c.ellipse(x, y - 131, 65, 99, 0, 0, TAU); c.fill();
        c.clip(); figura('guerreiro', x, y - 44, 152, 0.08); c.fillStyle = 'rgba(255,255,255,.16)'; const d = (t * 50) % 340 - 170; pol(x + d, y - 230, x + d + 30, y - 230, x + d - 30, y - 10, x + d - 60, y - 10); c.restore(); peca('espelho', x, y);
      },
      salao(x, y) { mastro(x - 112, y - 224, 54); mastro(x + 112, y - 224, 54); peca('salao', x, y); luzir(x - 8, y - 40, 130, QUENTE, 0.9); },
      grupo(x, y) { // três papéis lado a lado contra um inimigo maior
        peca('grupo', x, y); figura('malakor', x + 104, y - 8, 196, 0.5); figura('mago', x - 88, y - 26, 112, 0.2); figura('ladino', x - 46, y - 22, 112, 0.2); figura('guerreiro', x + 10, y - 12, 134, 0.1, false, QUENTE);
      },
      monolito(x, y) { luzir(x, y - 130, 190, QUENTE, 0.9); peca('monolito', x, y); luzir(x, y - 130, 110, QUENTE, 0.35); },
      forja(x, y) { peca('forja', x, y); chama(x - 34, y - 102, 58, 1); chama(x + 34, y - 102, 58, 3); chama(x, y - 100, 92, 2); },
      duelo(x, y) { peca('duelo', x, y); figura('guerreiro', x - 56, y - 30, 144, 0.3); figura('ladino', x + 58, y - 30, 140, 0.3, true); },
      trofeu(x, y) { luzir(x, y - 136, 190); peca('trofeu', x, y); },
      placares(x, y) { luzir(x - 62, y - 130, 130, QUENTE, 0.6); luzir(x + 62, y - 110, 130, FRIO, 0.6); peca('placares', x, y); }, // geral em ouro, temporada em gelo
      escadaria(x, y) { // degraus que sobem até sumir no céu
        for (let i = 11; i >= 0; i--) { const a = x - 70 + i * 19, b = y + 6 - i * 29 - (i > 2 ? Math.sin(t * 1.2 + i) * 4 : 0); c.globalAlpha = Math.max(0.14, 1 - i * 0.075); peca('degrau', a, b, 1 - i * 0.035, 0, regiaoEm(x)); }
        c.globalAlpha = 1; luzir(x + 142, y - 356, 90, QUENTE, 0.9); c.fillStyle = '#fff4cf'; const s = 13 + Math.sin(t * 2) * 2, a = x + 142, b = y - 356; pol(a, b - s * 1.7, a + s * 0.3, b - s * 0.3, a + s * 1.3, b, a + s * 0.3, b + s * 0.3, a, b + s * 1.7, a - s * 0.3, b + s * 0.3, a - s * 1.3, b, a - s * 0.3, b - s * 0.3);
      },
      estatuas(x, y) { peca('estatuas', x, y); [['guerreiro', -70, false], ['mago', 70, true]].forEach(([n, d, v], i) => figura(n, x + d, y - 36, 186, 0.6, v, i ? VERDE : QUENTE)); },
      farol(x, y) { peca('farol', x, y); chama(x - 24, y - 50, 90, 1); chama(x + 26, y - 50, 84, 4); chama(x, y - 54, 146, 2); }
    };

    const pira = (x, y, status) => {
      if (status === 'agora') { peca('fogueira', x, y); chama(x, y - 12, 34, x % 97); return; }
      peca('pira', x, y); if (status === 'feito') chama(x, y - 72, 32, x % 97);
    };

    /* ---------- camadas de fundo ---------- */
    const nevoa = (y, h, k, o) => { const g = c.createLinearGradient(0, y - h, 0, y); g.addColorStop(0, cor(k, 0)); g.addColorStop(1, cor(k, o)); c.fillStyle = g; c.fillRect(-ancora / Z, y - h, W / Z, h); };

    const enfeites = (par, passo, y, camada, s, seed) => {
      const desl = api.cam * par, meia = W / Z; let antes = -1;
      for (let i = Math.floor((desl - ancora / Z - 260) / passo); i * passo - desl < meia + 160; i++) {
        const x = i * passo + acaso(i + seed) * passo * 0.5, mundo = x / par; if (mundo < -900 || mundo > largura + 900) continue;
        const r = regiaoEm(mundo); let n = Math.floor(acaso(i * 7 + seed) * 4); if (n === antes) n = (n + 1) % 4; antes = n;
        if (camada === 1) sombra(x - desl, y + 2, 230 * s); misturar(api.cam, luz => peca(r.bioma + n, x - desl, y + acaso(i + 31) * 8, s * (0.8 + acaso(i * 3 + seed) * 0.4), camada, luz));
        if (r.bioma === 'selvagens' && camada === 1) luzir(x - desl + 40 + Math.sin(t + i) * 22, y - 70 + Math.cos(t * 0.8 + i * 2) * 16, 13, VERDE);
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
        // Aparelho lento: baixa a resolução aos poucos em vez de engasgar.
        const agora = performance.now(), passou = agora - (this.antes || agora); this.antes = agora;
        if (passou > 0 && passou < 200) { this.lento = (this.lento ?? 16) * 0.97 + passou * 0.03; if (this.lento > 30 && this.d > 1) { this.d = Math.max(1, this.d * 0.75); tela.width = W * this.d; tela.height = H * this.d; this.lento = 16; } }
        cavaleiro.avancar(Math.abs(est.x - (this.ux ?? est.x)), Math.abs(est.v), dt || 0.016); this.ux = est.x;
        c.setTransform(this.d, 0, 0, this.d, 0, 0);
        const g = c.createLinearGradient(0, 0, 0, chaoY); g.addColorStop(0, cor(P.topo)); g.addColorStop(0.52, cor(P.meio)); g.addColorStop(0.92, cor(P.hor)); c.fillStyle = g; c.fillRect(0, 0, W, H);

        // estrelas: só aparecem quando o céu está escuro
        const noite = limita(1 - (P.topo[0] + P.topo[1] + P.topo[2]) / 210, 0, 1);
        if (noite > 0.05) { c.fillStyle = '#fff'; for (let i = 0; i < 90; i++) { c.globalAlpha = noite * (0.25 + acaso(i + 9) * 0.6) * (0.75 + Math.sin(t * 1.3 + i) * 0.25); const s = acaso(i * 5) > 0.9 ? 2.4 : 1.3; c.fillRect((acaso(i) * W * 1.1 - this.cam * 0.006 % W + W) % W, acaso(i + 400) * chaoY * 0.55, s, s); } c.globalAlpha = 1; }
        const reg = regiaoEm(this.cam);
        if (reg.bioma === 'picos') { // aurora
          const f = limita(Math.min(this.cam - reg.ini, 500) / 500, 0, 1); [['120,255,214', 0], ['150,190,255', 2]].forEach(([k, s]) => { for (let i = 0; i < 100; i++) { const x = i / 100 * W, y = chaoY * (0.2 + s * 0.05) + Math.sin(i * 0.09 + t * 0.3 + s) * 34, h = 170 + Math.sin(i * 0.23 + t * 0.5 + s) * 46, q = c.createLinearGradient(0, y - h, 0, y); q.addColorStop(0, `rgba(${k},0)`); q.addColorStop(0.72, `rgba(${k},${0.24 * f})`); q.addColorStop(1, `rgba(${k},0)`); c.fillStyle = q; const e = Math.round(x); c.fillRect(e, y - h, Math.round((i + 1) / 100 * W) - e, h); } });
        }
        // sol ou lua
        const lx = W * (W < 760 ? 0.78 : 0.55) - (this.cam / largura - 0.5) * W * 0.12, ly = chaoY * (W < 760 ? 0.6 : 0.42), lr = limita(Math.min(W, H) * 0.085, 34, 76);
        const hl = c.createRadialGradient(lx, ly, lr * 0.8, lx, ly, lr * 5); hl.addColorStop(0, cor(P.lua, 0.42)); hl.addColorStop(1, cor(P.lua, 0)); c.fillStyle = hl; c.fillRect(0, 0, W, chaoY);
        if (folhas.ceu) {
          misturar(this.cam, r => { const k = tingir('lua' + r.bioma, 'ceu', [640, 0, 200, 200], hex(LUA[r.bioma])); c.drawImage(k, lx - lr * 1.06, ly - lr * 1.06, lr * 2.12, lr * 2.12); });
          for (let i = 0; i < 9; i++) { // nuvens: as mais baixas são menores e mais lentas
            const p = acaso(i + 40), w = (300 + acaso(i) * 380) * (1.25 - p * 0.6) * limita(W / 1100, 0.6, 1.2), T = W + 760, x = ((acaso(i + 20) * T - this.cam * (0.05 - p * 0.03) + t * (7 - p * 4)) % T + T) % T - 700, y = chaoY * (0.02 + p * 0.42);
            c.globalAlpha = 0.5 + acaso(i + 3) * 0.3; misturar(this.cam, r => { const b = tom(r), k = tingir('nuvem' + i % 4 + r.bioma, 'ceu', [0, i % 4 * 200, 640, 200], claro(mix(b.hor, b.luz, 0.4), 0.25), mix(b.meio, b.hor, 0.25), 0.42); c.drawImage(k, x, y, w, w * 0.3125); });
          }
          c.globalAlpha = 1;
        }

        c.save(); c.translate(ancora, chaoY); c.scale(Z, Z);
        faixa(0.07, 'serra0', 0, 1500, 394, -92); nevoa(-60, 230, P.hor, 0.6);
        faixa(0.14, 'serra1', 1, 1250, 234, -56); nevoa(-10, 150, P.hor, 0.55);
        enfeites(0.3, 190, -58, 2, 0.52, 3); nevoa(-26, 50, mix(P.serra, P.longe, 0.5), 1); c.fillStyle = cor(mix(P.serra, P.longe, 0.5)); c.fillRect(-ancora / Z, -26.5, W / Z, 90); faixa(0.3, 'serra1', 2, 760, 74, 6); nevoa(-4, 130, P.hor, 0.4);
        enfeites(0.6, 330, -18, 1, 0.8, 17); nevoa(4, 90, mix(P.meio, P.hor, 0.4), 0.42);

        /* mundo em escala 1 */
        c.translate(-this.cam, 0);
        const xe = this.cam - ancora / Z, xd = xe + W / Z;
        c.fillStyle = cor(P.chao); c.fillRect(xe - 5, 60, W / Z + 10, 500); terreno(xe, xd);
        const cg = c.createLinearGradient(0, -20, 0, 125); cg.addColorStop(0, cor(P.luz, 0.1)); cg.addColorStop(0.3, cor(P.chao, 0)); cg.addColorStop(1, cor(P.chao, 0.92)); c.fillStyle = cg; c.fillRect(xe - 5, 0, W / Z + 10, 126);
        regioes.slice(1).forEach(r => { const x = r.ini; if (x < xe - 300 || x > xd + 300) return; const y = solo(x) + 4; sombra(x - 119, y, 130); sombra(x + 119, y, 130); peca('fronteira', x, y); chama(x - 119, y - 322, 28, 1); chama(x + 119, y - 322, 28, 2); });
        marcos.forEach(m => { if (m.x < xe - 330 || m.x > xd + 330) return; const y = solo(m.x) + 4; c.save(); sombra(m.x, y, 330); if (m.status === 'agora') peca('andaime', m.x, y); MARCOS[m.marco](m.x, y); const px = m.x + 192, py = solo(px) + 6; sombra(px, py, 70); pira(px, py, m.status); c.restore(); });

        // cavaleiro
        const y = solo(est.x) + 16, inc = Math.atan((solo(est.x + 40) - solo(est.x - 40)) / 80);
        if (Math.abs(est.v) > 260 && dt && poeira.length < 60) poeira.push({ x: est.x - est.dir * 50, y: y - 2, vx: -est.dir * (20 + Math.random() * 50), vy: -18 - Math.random() * 34, v: 0, r: 5 + Math.random() * 8 });
        for (let i = poeira.length - 1; i >= 0; i--) { const p = poeira[i]; p.v += dt * 1.5; if (p.v >= 1) { poeira.splice(i, 1); continue; } p.x += p.vx * dt; p.y += p.vy * dt; c.fillStyle = cor(mix(P.chao, P.luz, 0.45), (1 - p.v) * 0.35); c.beginPath(); c.arc(p.x, p.y, p.r * (0.6 + p.v * 1.6), 0, TAU); c.fill(); }
        c.save(); c.translate(est.x, y); c.rotate(inc); c.scale(est.dir, 1); cavaleiro.desenhar(c, Math.abs(est.v), t, QUENTE); c.restore();

        // capim em primeiro plano
        const neve = reg.bioma === 'picos'; c.fillStyle = neve ? cor(mix(P.chao, P.luz, 0.4)) : cor(mix(P.chao, [0, 0, 0], 0.35));
        const df = this.cam * 0.32; for (let i = Math.floor((xe + df) / 58) - 1; i < (xd + df) / 58 + 1; i++) { const x = i * 58 - df + acaso(i) * 40, h = 16 + acaso(i + 7) * 26, v = Math.sin(t * 1.6 + i) * 4; if (neve) { c.beginPath(); c.ellipse(x, 96, 64, h * 0.6, 0, Math.PI, TAU); c.fill(); } else for (let k = -2; k <= 2; k++) pol(x + k * 6 - 3, 104, x + k * 11 + v, 96 - h + Math.abs(k) * 7, x + k * 6 + 3, 104); }
        c.fillRect(xe - 5, 96, W / Z + 10, 400);
        c.restore();

        // brasas, neve ou vaga-lumes no ar
        const k = { obsidiana: '#ff9a55', portao: '#ffb769', picos: '#ffffff', selvagens: '#b6ffd2' }[reg.bioma];
        if (k) { c.fillStyle = k; const cai = reg.bioma === 'picos'; for (let i = 0; i < 46; i++) { const u = (acaso(i + 60) + t * (0.03 + acaso(i) * 0.05)) % 1, x = ((acaso(i + 80) * W + Math.sin(t * 0.7 + i) * 26 - this.cam * 0.5 * Z) % W + W) % W; c.globalAlpha = Math.sin(u * Math.PI) * 0.8; const s = 1 + acaso(i + 5) * 1.8; c.beginPath(); c.arc(x, (cai ? u : 1 - u) * chaoY, s, 0, TAU); c.fill(); } c.globalAlpha = 1; }
      }
    };
    return api;
  };
})();
