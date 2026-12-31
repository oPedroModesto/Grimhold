# ⚔️ Grimhold: Crônicas da Cinza

RPG de navegador Dark Fantasy em **2.5D cinematográfico**, rodando 100% no cliente (HTML5, CSS3 e Vanilla JS) com autenticação e persistência na nuvem via **Supabase (Auth + PostgreSQL com RLS)**.

## Principais Recursos
- **Arena 2.5D 60 FPS:** Sprites de corpo inteiro com poses de ataque e defesa, câmera dinâmica, hit-stop, partículas e Web Audio sintetizado.
- **Conta na Nuvem Multi-Personagens:** Até 6 heróis por conta salvos automaticamente no PostgreSQL, com login obrigatório e sincronização entre dispositivos.
- **7 Zonas + Torre Infinita + 3 Dificuldades:** Normal, Pesadelo e Inferno, defesa percentual, Chefes com Fase 2 (Fúria <40% HP) e Auto-Farm desbloqueado por zona após derrotar o Chefe.
- **Progressão Endgame:** 6 slots de equipamentos, 6 Conjuntos (Sets) com peças próprias, Armário de Sets (2 espaços grátis + até 3 compráveis), Gemas e fusão, Forja (+25), Reforja, Bestiário, Contratos Diários, Constelações, Renascimento e Ranking Global PvP.
- **Guia de Drops (`#guia`):** chance de cada item por mundo, dificuldade, nível e Sorte, aberta a quem não tem conta. Os números saem das mesmas regras do sorteio (`LootTables`), então acompanham o balanceamento.

## Roadmap
- **`ROADMAP.html`**: o mundo para quem joga, com um cavaleiro que percorre os marcos. Textos e status ficam em `mundo/dados.js`.
- **`ROADMAP-equipe.html`**: detalhes técnicos de cada marco. O status vem do mesmo `mundo/dados.js`. Em `ROADMAP.html?equipe`, cada estandarte tem um link para esses detalhes.
- **`ferramentas/cavaleiro/`**: scripts que geram os quadros do cavaleiro (`mundo/arte/cavaleiro.webp`). O cavalo é modelado em 3D no Blender e o Guerreiro vem da arte da arena.
- **`ferramentas/mundo/`**: scripts que geram o cenário pintado. `mundo.py` modela e renderiza cada peça no Blender (módulo `bpy`) e `acabar.py` dá o acabamento e monta os atlas em `mundo/arte/` e o índice `mundo/pecas.js`. As cores de cada terra são aplicadas no navegador, por `mundo/cena.js`.

## Mudança para o Cloudflare Pages
O site ainda sai pelo GitHub Pages, no botão "Publicar site". Tudo está pronto para o Cloudflare Pages, com o DNS continuando na KingHost.

1. No Cloudflare, crie um projeto **Pages** (não Workers, que exige o DNS no Cloudflare) ligado a este repositório, com:
   - Production branch: `main`
   - Build command: `bash ferramentas/publicar/montar.sh`
   - Build output directory: `dist`
2. Em Settings > Build > Branch control, desligue a publicação automática de produção e as prévias dos outros branches.
3. Confira o jogo no endereço `.pages.dev`.
4. Em Custom domains, adicione `grimhold.modesto.pro`. **Só depois disso** mexa no DNS; na ordem inversa o site cai com erro 522.
5. Na KingHost, troque o destino do CNAME `grimhold` de `opedromodesto.github.io` para `<projeto>.pages.dev`.
6. Para voltar atrás, devolva o CNAME ao valor antigo. Mantenha o GitHub Pages ligado até o Cloudflare estar estável.

O login do Supabase e o webhook do Asaas não mudam, porque o endereço do jogo continua o mesmo.
O plano grátis proíbe coletar dados de cartão no próprio site: o pagamento com cartão deve continuar na página do Asaas.

## Retorno dos jogadores
O jogo registra um dia jogado por conta (`player_days`). Para ver jogadores por dia, quantos voltaram depois de 1, 7 e 30 dias e quantos abriram a loja e pagaram, rode no SQL Editor do Supabase:

```sql
SELECT * FROM public.player_report();
```

## Versões menino e menina
Cada herói guarda `look` (`m` ou `f`) no save. A arte das heroínas foi criada com o Stable Diffusion XL 1.0, a partir das poses dos heróis:

- `ferramentas/herois/gerar.py`: textos, poses de partida e retoques usados para criar as imagens.
- `ferramentas/herois/acabar.py`: tira o fundo, põe o contorno e os escudos e grava em `assets/`.

## Artes dos itens
Cada item tem arte própria em `assets/items/<subtipo>_<conjunto ou raridade>.webp`.
Para mudar ou criar peças, edite `ferramentas/itens/temas.py` (cores e lista) e `modelar.py` (formas), e rode:

```
pip install bpy pillow scipy numpy
python ferramentas/itens/modelar.py /tmp/itens sword_ash   # filtro opcional; pula o que já existe
python ferramentas/itens/pintar.py /tmp/itens
```
Um conjunto novo também precisa da entrada em `GameData.sets`, no `index.html`.
