# ⚔️ Grimhold: Crônicas da Cinza

RPG de navegador Dark Fantasy em **2.5D cinematográfico**, rodando 100% no cliente (HTML5, CSS3 e Vanilla JS) com autenticação e persistência na nuvem via **Supabase (Auth + PostgreSQL com RLS)**.

## Principais Recursos
- **Arena 2.5D 60 FPS:** Sprites de corpo inteiro com poses de ataque e defesa, câmera dinâmica, hit-stop, partículas e Web Audio sintetizado.
- **Conta na Nuvem Multi-Personagens:** Até 6 heróis por conta salvos automaticamente no PostgreSQL, com login obrigatório e sincronização entre dispositivos.
- **7 Zonas + Torre Infinita + 3 Dificuldades:** Normal, Pesadelo e Inferno, defesa percentual, Chefes com Fase 2 (Fúria <40% HP) e Auto-Farm desbloqueado por zona após derrotar o Chefe.
- **Progressão Endgame:** 6 slots de equipamentos, 6 Conjuntos (Sets) com peças próprias, Armário de Sets (2 espaços grátis + até 3 compráveis), Gemas e fusão, Forja (+25), Reforja, Bestiário, Contratos Diários, Constelações, Níveis Paragon e Ranking Global PvP.
- **Guia de Drops (`#guia`):** chance de cada item por mundo, dificuldade, nível e Sorte, aberta a quem não tem conta. Os números saem das mesmas regras do sorteio (`LootTables`), então acompanham o balanceamento.

## Roadmap
- **`ROADMAP.html`**: o mundo para quem joga, com um cavaleiro que percorre os marcos. Textos e status ficam em `mundo/dados.js`.
- **`ROADMAP-equipe.html`**: detalhes técnicos de cada marco. O status vem do mesmo `mundo/dados.js`. Em `ROADMAP.html?equipe`, cada estandarte tem um link para esses detalhes.
- **`ferramentas/cavaleiro/`**: scripts que geram os quadros do cavaleiro (`mundo/arte/cavaleiro.webp`). O cavalo é modelado em 3D no Blender e o Guerreiro vem da arte da arena.
- **`ferramentas/mundo/`**: scripts que geram o cenário pintado. `mundo.py` modela e renderiza cada peça no Blender (módulo `bpy`) e `acabar.py` dá o acabamento e monta os atlas em `mundo/arte/` e o índice `mundo/pecas.js`. As cores de cada terra são aplicadas no navegador, por `mundo/cena.js`.

## Publicação no Cloudflare Pages
O site fica no projeto `grimhold` do Cloudflare Pages (https://grimhold-55p.pages.dev). O DNS continua na KingHost, onde o CNAME `grimhold` aponta para `grimhold-55p.pages.dev`.

- Montagem: `bash ferramentas/publicar/montar.sh`, que deixa em `dist/` só o que o jogador baixa.
- Endereços: `_redirects` faz `/roadmap` e `/roadmap-equipe` funcionarem em minúsculas.
- Commits na `main` não publicam nada sozinhos: a publicação automática e as prévias de branches estão desligadas em Settings > Build > Branch control.
- Para voltar ao GitHub Pages, devolva o CNAME `grimhold` para `opedromodesto.github.io`. O botão "Publicar site" da aba Actions só atualiza essa cópia antiga.
- O plano grátis proíbe coletar dados de cartão no próprio site: o pagamento com cartão deve continuar na página do Asaas.

## Níveis Paragon
No nível 100, o XP passa a encher níveis Paragon, sem fim. Cada um dá 1 ponto para distribuir. Os bônus e os tetos ficam em `GameData.paragon`, no `index.html`, e o banco confere os mesmos tetos em `validate_character_save()`: mude os dois juntos. O ritmo fica em `BALANCE.PARAGON_XP_BASE` e `PARAGON_XP_GROWTH`.

## Reset dos personagens
Cada save guarda a era em que foi criado, e `public.save_era()` diz qual é a era atual. O jogo recomeça no nível 1 todo herói de uma era anterior, e o banco recusa esses saves. Compras ficam em `account_entitlements` e não mudam; do Passe, só o XP e as missões recomeçam.

Ordem do primeiro reset: `20261231_paragon.sql`, publicar o site e, por último, `20261231_reset_dos_personagens.sql`, que guarda uma cópia dos heróis em `characters_antes_do_reset` e do Passe em `passe_antes_do_reset`.

## Ranking e missões do Passe no servidor
O banco abre e encerra cada duelo (`start_pvp_duel()` e `finish_pvp_duel()`), calcula os pontos em `pvp_win_gain()` e `pvp_lose_cost()` (curva de Elo, pela distância de ELO) e guarda o histórico em `public.pvp_duels`. O ELO enviado no save é ignorado. A regra dos pontos também está em `RankingSystem.duelReward` e `duelLoss`, no `index.html`, para mostrar quanto cada rival vale, e os rivais do jogo estão em `GameData.rivals` e em `public.pvp_npcs`: mude os dois lados juntos.

O progresso das missões fica em `public.season_progress`, por conta. O jogo envia em lotes (`report_season_progress()`), e o banco aceita até um ritmo máximo por hora e por dia; o que passa disso vai no envio seguinte. Duelos e dias jogados são contados pelo próprio banco.

Ordem: rodar `20270102_ranking_e_missoes_no_servidor.sql` e, logo em seguida, publicar o site. Entre os dois, duelos feitos em uma página antiga não contam.

Últimos duelos, para conferir uma pontuação:

```sql
SELECT started_at, hero_name, rival_id, rival_elo, my_elo, result, delta FROM public.pvp_duels ORDER BY started_at DESC LIMIT 100;
```

O ELO anterior ao reset de 01/01/2027 está em `elo_antes_do_reset`.

## E-mails da conta
A confirmação de cadastro e a troca de senha saem de `grimhold@modesto.pro` pelo Resend (plano grátis: 100 por dia, 3.000 por mês), ligado ao SMTP do Supabase Auth. Os modelos ficam em `supabase/templates/`, mas mudar o arquivo não muda o e-mail: cole o HTML em Authentication > Emails no painel do Supabase.

| Modelo no Supabase | Arquivo | Assunto |
|---|---|---|
| Confirm sign up | `confirmar-cadastro.html` | Confirme sua conta em Grimhold |
| Reset password | `trocar-senha.html` | Troque sua senha em Grimhold |

## Retorno dos jogadores
O jogo registra um dia jogado por conta (`player_days`). Para ver jogadores por dia, quantos voltaram depois de 1, 7 e 30 dias e quantos abriram a loja e pagaram, rode no SQL Editor do Supabase:

```sql
SELECT * FROM public.player_report();
```

## Versões menino e menina
Cada herói guarda `look` (`m` ou `f`) no save. A arte das heroínas foi criada com o Stable Diffusion XL 1.0, a partir das poses dos heróis:

- `ferramentas/herois/gerar.py`: textos, poses de partida e retoques usados para criar as imagens.
- `ferramentas/herois/acabar.py`: tira o fundo, põe o contorno e os escudos e grava em `assets/`.

## Arena do Chefe Mundial
Cada Titã tem arena e corpo próprios em `assets/titans/`, criados com o Stable Diffusion XL 1.0. O jogo só baixa os do Titã da semana, quando a tela dele abre:

- `ferramentas/titas/gerar.py`: textos e sprites de partida usados para criar as imagens.
- `ferramentas/titas/acabar.py`: recorta o corpo e separa a beirada da plataforma, que cobre os pés dele.

## Cenários das zonas
Cada zona tem a sua paisagem em `assets/cenarios/<theme>.webp`, criada com o Stable Diffusion XL 1.0 e o SDXL-Lightning. O jogo só baixa a da zona em que o jogador entra. Cor, névoa e movimento das partículas ficam em `ZONE_AIR`, no `index.html`. A Torre e os duelos continuam na Catedral.

- `ferramentas/cenarios/gerar.py`: textos da paisagem e do piso de cada zona.
- `ferramentas/cenarios/acabar.py`: corta no formato da arena e grava em `assets/cenarios/`.

## Pets
Os sete pets ficam em `assets/pets/`, criados com o Stable Diffusion XL 1.0. Preço, bônus, tamanho, passo e fagulhas de cada um ficam em `PETS`, no `index.html`, e `BattleRenderer.drawPet()` anima a imagem parada. O preço também está em `public.pet_cost()`: mude os dois juntos. A Raposinha de Brasa é grátis para quem vence o primeiro Chefe (`claim_free_pet()`). Sem a migração `20261231_pets.sql`, a tela mostra "Em breve".

- `ferramentas/pets/gerar.py`: textos usados para criar as imagens.
- `ferramentas/pets/acabar.py`: tira o fundo, vira para a direita e grava em `assets/pets/`.

## Artes dos itens
Cada item tem arte própria em `assets/items/<subtipo>_<conjunto ou raridade>.webp`.
Para mudar ou criar peças, edite `ferramentas/itens/temas.py` (cores e lista) e `modelar.py` (formas), e rode:

```
pip install bpy pillow scipy numpy
python ferramentas/itens/modelar.py /tmp/itens sword_ash   # filtro opcional; pula o que já existe
python ferramentas/itens/pintar.py /tmp/itens
```
Um conjunto novo também precisa da entrada em `GameData.sets`, no `index.html`.
