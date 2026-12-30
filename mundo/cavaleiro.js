/* Cavaleiro 2.5D: folha de quadros com o Guerreiro da arena montado num cavalo de guerra.
   Quadros de 600x450 em mundo/arte/cavaleiro.webp, 5 por linha: 0-11 galope, 12-23 passo, 24 parado.
   Origem do desenho no chão, sob o meio do corpo, olhando para a direita. */
(() => {
  const LARG = 600, ALT = 450, COLUNAS = 5, POR_ANDAR = 12;
  const ESCALA = 0.5, CHAO_X = 300, CHAO_Y = 429;       // tamanho no mundo e ponto do chão dentro do quadro
  const CICLO = { galope: 312, passo: 79 };             // distância de uma passada completa: evita patas deslizando
  const INICIO = { galope: 0, passo: 12, parado: 24 };

  window.criarCavaleiro = aoCarregar => {
    const folha = new Image(); let pronta = false;
    folha.onload = () => { pronta = true; aoCarregar && aoCarregar(); };
    folha.src = 'mundo/arte/cavaleiro.webp';
    let fase = 0, andar = 'parado', antes = null, troca = 0;

    const quadro = (c, a) => {
      const k = INICIO[a] + (a === 'parado' ? 0 : Math.floor(fase * POR_ANDAR) % POR_ANDAR);
      c.drawImage(folha, k % COLUNAS * LARG, Math.floor(k / COLUNAS) * ALT, LARG, ALT, -CHAO_X, -CHAO_Y, LARG, ALT);
    };
    return {
      avancar(dist, vel, dt) {
        const novo = vel < 12 ? 'parado' : vel < (andar === 'galope' ? 150 : 190) ? 'passo' : 'galope'; // folga para não oscilar
        if (novo !== andar) { antes = andar; andar = novo; troca = 1; }
        troca = Math.max(0, troca - dt / 0.14);
        if (andar !== 'parado') fase = (fase + Math.min(dist / CICLO[andar], 2.6 * dt)) % 1;
      },
      desenhar(c, vel, t, luz) {
        c.fillStyle = 'rgba(0,0,0,.42)';
        c.beginPath(); c.ellipse(0, 3, 98, 8, 0, 0, Math.PI * 2); c.fill();
        if (!pronta) return;
        c.globalCompositeOperation = 'lighter'; c.globalAlpha = 0.55; c.drawImage(luz, -170, -270, 340, 300);
        c.globalAlpha = 1; c.globalCompositeOperation = 'source-over';
        c.save(); c.scale(ESCALA, ESCALA * (andar === 'parado' ? 1 + Math.sin(t * 1.9) * 0.006 : 1));
        quadro(c, andar);
        if (troca > 0 && antes) { c.globalAlpha = troca; quadro(c, antes); c.globalAlpha = 1; }
        c.restore();
      }
    };
  };
})();
