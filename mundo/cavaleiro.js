/* Cavaleiro e cavalo desenhados por código. Origem no chão, sob o meio do corpo, olhando para a direita. */
(() => {
  const TAU = Math.PI * 2;
  const lerp = (a, b, t) => a + (b - a) * t;
  const suave = (a, b, x) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };

  // Ordem das patas: traseira longe, dianteira longe, traseira perto, dianteira perto.
  const PASSO = [0.5, 0.75, 0, 0.25];
  const GALOPE = [0.12, 0.56, 0, 0.44];

  function membro(c, a, b, wa, wb) {
    const an = Math.atan2(b[1] - a[1], b[0] - a[0]) + Math.PI / 2, x = Math.cos(an), y = Math.sin(an);
    c.beginPath();
    c.moveTo(a[0] + x * wa, a[1] + y * wa); c.lineTo(b[0] + x * wb, b[1] + y * wb);
    c.arc(b[0], b[1], wb, an, an + Math.PI, true);
    c.lineTo(a[0] - x * wa, a[1] - y * wa);
    c.arc(a[0], a[1], wa, an + Math.PI, an, true);
    c.fill();
  }

  function junta(a, b, l1, l2, lado) {
    let dx = b[0] - a[0], dy = b[1] - a[1], d = Math.hypot(dx, dy);
    const max = l1 + l2 - 0.4;
    if (d > max) { b = [a[0] + dx / d * max, a[1] + dy / d * max]; d = max; }
    const base = Math.atan2(b[1] - a[1], b[0] - a[0]);
    const k = Math.acos(Math.min(1, Math.max(-1, (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d))));
    return [[a[0] + Math.cos(base + lado * k) * l1, a[1] + Math.sin(base + lado * k) * l1], b];
  }

  // Fita que ondula: cauda, crina e capa.
  function fita(c, x, y, ang, comp, n, larg, onda, t, fase, curva, rasgo) {
    const cima = [], baixo = [];
    let a = ang, px = x, py = y;
    for (let i = 0; i <= n; i++) {
      const u = i / n, l = larg(u), nx = -Math.sin(a), ny = Math.cos(a);
      cima.push([px - nx * l, py - ny * l]); baixo.push([px + nx * l, py + ny * l]);
      a = ang + curva * u + Math.sin(t * 7 - i * 0.95 + fase) * onda * u;
      px += Math.cos(a) * comp / n; py += Math.sin(a) * comp / n;
    }
    c.beginPath(); c.moveTo(...cima[0]);
    for (let i = 1; i < cima.length; i++) c.lineTo(...cima[i]);
    if (rasgo) for (let k = 1; k < 6; k++) { const [x1, y1] = cima[n], [x2, y2] = baixo[n], d = k % 2 ? 11 : -3;
      c.lineTo(lerp(x1, x2, k / 6) - Math.cos(a) * d, lerp(y1, y2, k / 6) - Math.sin(a) * d); }
    for (let i = baixo.length - 1; i >= 0; i--) c.lineTo(...baixo[i]);
    c.closePath(); c.fill();
    return { cima, baixo };
  }

  window.criarCavaleiro = () => {
    let fase = 0;
    return {
      avancar(dist, vel, dt) {
        const g = suave(110, 330, vel);
        const ciclo = lerp(74, 285, g);
        fase = (fase + Math.min(dist / ciclo, 2.7 * dt)) % 1;
      },
      desenhar(c, vel, t, luz) {
        const g = suave(110, 330, vel), parado = 1 - suave(4, 60, vel);
        const duty = lerp(0.62, 0.3, g), passada = lerp(46, 88, g), alt = lerp(11, 25, g);
        const bal = Math.sin(fase * TAU);
        const incl = lerp(0, bal * 0.075, g);
        const salto = lerp(Math.sin(fase * TAU * 2) * 1.4, -5 - Math.cos(fase * TAU + 0.6) * 6, g) * (1 - parado)
          + parado * Math.sin(t * 1.8) * 0.7;
        const gira = (x, y) => {
          const py = y + 90, co = Math.cos(incl), si = Math.sin(incl);
          return [x * co - py * si, x * si + py * co - 90 + salto];
        };

        const patas = [0, 1, 2, 3].map(i => {
          const frente = i % 2 === 1, perto = i > 1;
          const p = (fase + lerp(PASSO[i], GALOPE[i], g)) % 1;
          let fx, fy;
          if (p < duty) { fx = passada * (0.5 - p / duty); fy = 0; }
          else { const u = (p - duty) / (1 - duty); fx = passada * (-0.5 + u * u * (3 - 2 * u)); fy = -alt * Math.sin(Math.PI * u) * (frente ? 1.15 : 1); }
          const ficar = [perto ? -5 : 7, 0];
          fx = lerp(fx, ficar[0], parado); fy = lerp(fy, 0, parado);
          const cx = frente ? 42 + g * 6 : -46 - g * 4;
          const voo = -fy / 25;
          const j = gira(frente ? 38 : -42, frente ? -80 : -84);
          const tornozelo = [cx + fx - 4 - voo * 7, fy - 12 + voo * 2];
          const [joelho, tn] = junta(j, tornozelo, frente ? 36 : 40, frente ? 34.5 : 38, frente ? -1 : 1);
          return { frente, perto, j, joelho, tn, casco: [tn[0] + 5 - voo * 9, tn[1] + 11 - voo * 2], voo };
        });

        const pata = (p) => {
          if (p.perto) {
            const cx = c.createLinearGradient(0, p.j[1] - 14, 0, p.j[1] + 36);
            cx.addColorStop(0, '#d0c9c7'); cx.addColorStop(1, '#928b94'); c.fillStyle = cx;
          } else c.fillStyle = '#6f6a78';
          membro(c, p.j, p.joelho, p.frente ? 11 : 16, p.frente ? 5.6 : 6.6);
          c.fillStyle = p.perto ? '#8f8891' : '#57525f';
          membro(c, p.joelho, p.tn, p.frente ? 5.2 : 6, 3.6);
          membro(c, p.tn, p.casco, 3.9, 4);
          c.fillStyle = '#25202a';
          c.beginPath(); const [x, y] = p.casco;
          c.moveTo(x - 4, y - 4); c.lineTo(x + 4, y - 4); c.lineTo(x + 7, y + 2); c.lineTo(x - 6, y + 2); c.fill();
        };

        // sombra
        c.fillStyle = 'rgba(0,0,0,.34)';
        c.beginPath(); c.ellipse(0, 2, 88 - salto, 7, 0, 0, TAU); c.fill();

        patas.filter(p => !p.perto).forEach(pata);

        c.save();
        c.translate(0, -90 + salto); c.rotate(incl); c.translate(0, 90);

        // cauda
        c.fillStyle = '#38323f';
        fita(c, -60, -105, lerp(1.95, 2.95, g), lerp(68, 84, g), 9, u => 0.6 + Math.sin(0.35 + u * 2.75) * 9, 0.35 + g * 0.2, t, 0, lerp(-0.4, 0.15, g));

        // haste com lanterna, na mão de trás
        const tronco = lerp(0.02, 0.24, g);
        c.save(); c.translate(-4, -116); c.rotate(tronco);
        c.strokeStyle = '#4a3a33'; c.lineWidth = 3.6; c.lineCap = 'round';
        c.beginPath(); c.moveTo(20, 24); c.lineTo(33, -128); c.stroke();
        c.strokeStyle = '#c3ccd6'; c.lineWidth = 3;
        c.beginPath(); c.moveTo(33, -128); c.lineTo(34.5, -146); c.stroke();
        c.beginPath(); c.moveTo(32, -118); c.lineTo(50, -121); c.stroke();
        c.save(); c.translate(50, -121); c.rotate(Math.sin(t * 3.1) * 0.12 + g * (0.45 + bal * 0.2) - tronco);
        c.lineWidth = 1.5; c.beginPath(); c.moveTo(0, 0); c.lineTo(0, 9); c.stroke();
        c.globalCompositeOperation = 'lighter';
        c.drawImage(luz, -75, -57, 150, 150);
        c.globalCompositeOperation = 'source-over';
        c.fillStyle = '#ffe2a0'; c.fillRect(-5, 11, 10, 14);
        c.fillStyle = '#2a2026'; c.beginPath(); c.moveTo(-8, 12); c.lineTo(0, 5); c.lineTo(8, 12); c.fill();
        c.fillRect(-7, 24, 14, 3); c.fillRect(-1, 11, 2, 14); c.restore(); c.restore();

        // pescoço
        const pa = lerp(-1.0 + Math.sin(t * 0.9) * 0.03, -0.66 + bal * 0.09, g);
        const nuca = [40 + Math.cos(pa) * 56, -102 + Math.sin(pa) * 56];
        const corpo = c.createLinearGradient(0, -125, 0, -55);
        corpo.addColorStop(0, '#e9e3dc'); corpo.addColorStop(0.5, '#c6bfbf'); corpo.addColorStop(1, '#827b88');
        const pesc = c.createLinearGradient(30, -130, 62, -100);
        pesc.addColorStop(0, '#e9e3dc'); pesc.addColorStop(1, '#a39ca3');
        c.fillStyle = pesc;
        c.beginPath(); c.moveTo(14, -113);
        c.quadraticCurveTo(38, -122, nuca[0] - 9, nuca[1] - 5);
        c.lineTo(nuca[0] + 9, nuca[1] + 13);
        c.quadraticCurveTo(60, -104, 61, -80); c.lineTo(28, -76); c.closePath(); c.fill();

        // corpo
        c.fillStyle = corpo;
        c.beginPath(); c.moveTo(-63, -103);
        c.bezierCurveTo(-52, -121, -28, -117, -6, -110);
        c.bezierCurveTo(8, -107, 20, -114, 32, -116);
        c.bezierCurveTo(52, -112, 66, -94, 58, -76);
        c.bezierCurveTo(48, -60, 14, -57, -8, -60);
        c.bezierCurveTo(-26, -62, -36, -68, -46, -68);
        c.bezierCurveTo(-64, -70, -72, -88, -63, -103); c.fill();
        c.fillStyle = 'rgba(64,54,74,.2)';
        c.beginPath(); c.ellipse(-44, -86, 17, 20, 0.35, 0, TAU); c.fill();

        // cabeça
        c.save(); c.translate(nuca[0], nuca[1]); c.rotate(lerp(0.86, 0.6, g) - bal * 0.05 * g);
        c.fillStyle = '#d5cecb';
        c.beginPath(); c.moveTo(-9, 2); c.quadraticCurveTo(-4, -10, 12, -9);
        c.lineTo(38, -4); c.quadraticCurveTo(48, -1, 47, 6); c.quadraticCurveTo(45, 12, 36, 11);
        c.quadraticCurveTo(24, 10, 18, 16); c.quadraticCurveTo(6, 20, -4, 14); c.closePath(); c.fill();
        c.fillStyle = '#7d7682'; c.beginPath(); c.moveTo(36, -4); c.quadraticCurveTo(48, -1, 47, 6); c.quadraticCurveTo(45, 12, 35, 11); c.closePath(); c.fill();
        c.fillStyle = '#5b6673'; c.beginPath(); c.moveTo(-3, -9); c.lineTo(12, -11); c.lineTo(33, -6); c.lineTo(27, -2); c.lineTo(8, -4); c.closePath(); c.fill();
        c.fillStyle = '#e6dfd8'; c.beginPath(); c.moveTo(-7, -4); c.lineTo(-13, -19); c.lineTo(2, -9); c.fill();
        c.fillStyle = '#1b161f'; c.beginPath(); c.arc(12, 0, 2.3, 0, TAU); c.arc(42, 3, 1.5, 0, TAU); c.fill();
        c.strokeStyle = '#5a2a22'; c.lineWidth = 2;
        c.beginPath(); c.moveTo(29, -6); c.lineTo(28, 11); c.moveTo(28, 4); c.lineTo(2, 10); c.lineTo(-4, -6); c.stroke();
        c.restore();

        // crina
        c.fillStyle = '#38323f';
        for (let i = 0; i < 6; i++) {
          const u = i / 5, x = lerp(nuca[0] - 7, 24, u), y = lerp(nuca[1] - 7, -117, u) - Math.sin(u * Math.PI) * 2;
          fita(c, x, y, lerp(2.0, 2.75, g), lerp(24, 31, g), 5, v => 5.5 * (1 - v) + 0.6, 0.3, t, i * 0.8, lerp(-0.2, 0.3, g));
        }

        // rédeas, manta e sela
        c.strokeStyle = '#5a2a22'; c.lineWidth = 2;
        c.beginPath(); c.moveTo(nuca[0] + 17, nuca[1] + 26); c.quadraticCurveTo(52, -114, 31, -132); c.stroke();
        c.beginPath(); c.moveTo(22, -112); c.quadraticCurveTo(46, -92, 60, -88); c.stroke();
        c.fillStyle = '#2f3a4b';
        c.beginPath(); c.moveTo(-32, -116); c.lineTo(22, -113); c.lineTo(19, -77); c.lineTo(-6, -70); c.lineTo(-32, -77); c.closePath(); c.fill();
        c.strokeStyle = '#d2a64f'; c.lineWidth = 2.4;
        c.beginPath(); c.moveTo(-31, -81); c.lineTo(-6, -74); c.lineTo(18, -81); c.stroke();
        c.fillStyle = '#3d241f'; c.beginPath(); c.moveTo(-28, -122); c.quadraticCurveTo(-6, -105, 17, -121); c.lineTo(13, -108); c.lineTo(-22, -109); c.fill();

        // cavaleiro
        c.save(); c.translate(-4, -116); c.rotate(tronco);
        // capa
        c.fillStyle = '#7c1720';
        fita(c, -3, -40, lerp(1.95, 2.86, g), lerp(62, 92, g), 9, u => 8 + u * 15, 0.16 + g * 0.24, t, 0.5, lerp(-0.1, 0.22, g), true);
        c.fillStyle = '#b3252f';
        fita(c, -1, -43, lerp(1.92, 2.8, g), lerp(56, 84, g), 9, u => 7 + u * 10, 0.16 + g * 0.24, t, 0.2, lerp(-0.1, 0.22, g), true);
        // tronco
        const aco = c.createLinearGradient(-12, 0, 16, 0);
        aco.addColorStop(0, '#4b5563'); aco.addColorStop(0.55, '#8b97a5'); aco.addColorStop(1, '#dfe6ec');
        c.fillStyle = '#3a4350'; c.beginPath(); c.moveTo(-13, -14); c.lineTo(13, -14); c.lineTo(17, 7); c.lineTo(-15, 7); c.fill();
        c.fillStyle = aco;
        c.beginPath(); c.moveTo(-10, -12); c.quadraticCurveTo(-17, -36, -8, -46); c.lineTo(10, -46); c.quadraticCurveTo(20, -32, 13, -12); c.closePath(); c.fill();
        c.fillStyle = '#d2a64f'; c.fillRect(-11, -15, 25, 4);
        // elmo
        c.save(); c.translate(4, -58); c.rotate(-tronco * 0.7);
        c.fillStyle = '#ded3bd';
        c.beginPath(); c.moveTo(-7, -5); c.quadraticCurveTo(-24, -9, -21, -27); c.quadraticCurveTo(-14, -16, -4, -13); c.fill();
        c.beginPath(); c.moveTo(6, -9); c.quadraticCurveTo(22, -12, 20, -29); c.quadraticCurveTo(12, -19, 2, -14); c.fill();
        c.fillStyle = aco; c.beginPath(); c.moveTo(-10, 11); c.lineTo(-11, -3); c.quadraticCurveTo(-8, -16, 2, -16); c.quadraticCurveTo(13, -14, 13, -2); c.lineTo(11, 9); c.lineTo(3, 13); c.closePath(); c.fill();
        c.fillStyle = '#12101a'; c.beginPath(); c.moveTo(1, -3); c.lineTo(13, -4); c.lineTo(13, 0); c.lineTo(8, 0); c.lineTo(8, 9); c.lineTo(5, 9); c.lineTo(5, 1); c.lineTo(1, 1); c.fill();
        c.restore();
        // braço
        c.fillStyle = '#59636f'; membro(c, [0, -38], [11, -20], 6, 5);
        c.fillStyle = '#8b97a5'; membro(c, [11, -20], [33, -17], 5, 4);
        c.fillStyle = '#3a2a2a'; c.beginPath(); c.arc(35, -17, 4.6, 0, TAU); c.fill();
        c.fillStyle = '#b9c4ce'; c.beginPath(); c.ellipse(-1, -40, 10, 8, -0.3, 0, TAU); c.fill();
        c.fillStyle = '#6d7885'; c.beginPath(); c.moveTo(-10, -39); c.lineTo(8, -36); c.lineTo(4, -29); c.lineTo(-8, -32); c.fill();
        c.restore();
        // perna e espada
        c.save(); c.translate(-10, -112); c.rotate(2.55 + g * 0.12);
        c.fillStyle = '#2a2230'; c.fillRect(0, -3, 62, 6); c.fillStyle = '#d2a64f'; c.fillRect(-3, -8, 4, 16); c.fillRect(57, -3.5, 6, 7);
        c.fillStyle = '#4a3a33'; c.fillRect(-16, -2.5, 13, 5); c.restore();
        c.fillStyle = '#6d7885'; membro(c, [-4, -112], [17, -98], 9, 7);
        c.fillStyle = '#8b97a5'; membro(c, [17, -98], [10, -72], 6.5, 5);
        c.fillStyle = '#c9d3dc'; c.beginPath(); c.arc(18, -98, 6.5, 0, TAU); c.fill();
        c.fillStyle = '#4b5563'; c.beginPath(); c.moveTo(4, -75); c.lineTo(15, -75); c.lineTo(25, -66); c.lineTo(5, -65); c.fill();
        c.strokeStyle = '#d2a64f'; c.lineWidth = 2; c.beginPath(); c.moveTo(9, -80); c.lineTo(8, -63); c.lineTo(21, -63); c.stroke();
        c.restore();

        patas.filter(p => p.perto).forEach(pata);
      }
    };
  };
})();
