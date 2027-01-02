/* Roadmap público: textos para quem joga e status de cada marco.
   status: 'feito' (já está no jogo) | 'agora' (em construção) | 'depois' (planejado)
   ROADMAP.html desenha o mundo a partir daqui; ROADMAP-equipe.html usa o mesmo status.
   Este arquivo é público: não escreva aqui metas de receita nem falhas de segurança. */
window.MUNDO = [
  {
    id: 't0_foundation', nome: 'Cidadela de Grimhold', bioma: 'cidadela',
    lore: 'Aqui tudo começou. Estas terras já foram conquistadas e estão abertas para você.',
    marcos: [
      { id: 'm_engine_25d', marco: 'arena', status: 'feito', titulo: 'Arena 2.5D',
        texto: 'Heróis e heroínas em cada classe, combate com poses de ataque e defesa, 28 monstros para enfrentar, mais de 130 artes de equipamento, 7 conjuntos completos, armário de sets e 4 auras para o seu herói.' },
      { id: 'm_supabase_cloud', marco: 'podio', status: 'feito', titulo: 'Heróis na nuvem e ranking',
        texto: 'Sua conta guarda vários heróis e abre em qualquer aparelho. O ranking global mostra quem manda em Grimhold, com duelos entre jogadores.' },
      { id: 'm_monetization_core', marco: 'mercado', status: 'feito', titulo: 'Loja e Passe de Temporada',
        texto: 'O mercado abriu as portas, com VIP, cupons e o Passe da primeira temporada: três meses e 20 níveis, que sobem com missões diárias, semanais e da temporada.' }
    ]
  },
  {
    id: 't1_launch', nome: 'Portão dos Aventureiros', bioma: 'portao',
    lore: 'É aqui que estamos agora, preparando a entrada para receber os primeiros aventureiros.',
    marcos: [
      { id: 'm_asaas_live', marco: 'bau', status: 'feito', titulo: 'PIX com crédito automático',
        texto: 'Pagou, recebeu. A compra cai na sua conta sozinha, mesmo que você feche o jogo antes.' },
      { id: 'm_xp_por_zona', marco: 'degraus', status: 'feito', titulo: 'XP no ritmo de cada zona',
        texto: 'Cada zona rende XP completo na faixa de nível dela. Passou da faixa? O ganho cai, mesmo com o jogo fechado, e o caminho é encarar a próxima zona.' },
      { id: 'm_inventario_slots', marco: 'armario', status: 'feito', titulo: 'Mochila em espaços',
        texto: 'A mochila é uma grade de espaços, com filtro e ordenação. Arraste cada peça para o herói ou para o Armário e monte seus conjuntos.' },
      { id: 'm_seo_og_favicon', marco: 'brasao', status: 'feito', titulo: 'O brasão de Grimhold',
        texto: 'O jogo ganhou brasão na aba do navegador e um cartão próprio para quando você manda o link aos amigos.' },
      { id: 'm_telemetry', marco: 'ampulheta', status: 'feito', titulo: 'Quem volta para a batalha',
        texto: 'O reino agora conta quantos aventureiros voltam depois de 1, 7 e 30 dias. É assim que descobrimos onde a jornada trava e o que melhorar.' },
      { id: 'm_auth_emails', marco: 'corvos', status: 'feito', titulo: 'Correio dos corvos',
        texto: 'Os e-mails da sua conta em português e com a cara do jogo, da confirmação do cadastro à troca de senha.' },
      { id: 'm_elo_servidor', marco: 'guarda', status: 'agora', titulo: 'Pontos do ranking no servidor',
        texto: 'Os pontos de cada duelo passam a ser calculados e guardados pelo servidor, com as mesmas regras para todos. É a nossa prioridade agora.' },
      { id: 'm_passe_servidor', marco: 'selo', status: 'depois', titulo: 'Missões do Passe conferidas',
        texto: 'O servidor passa a acompanhar o progresso das missões, para que cada recompensa do Passe seja de quem jogou por ela.' },
      { id: 'm_droprates_ui_legal', marco: 'pergaminho', status: 'agora', titulo: 'Chances de drop às claras',
        texto: 'O Guia de Drops mostra a chance de cada item por mundo, dificuldade, nível e Sorte. Faltam os termos de uso e a política de privacidade.' }
    ]
  },
  {
    id: 't2_content', nome: 'Terras Selvagens', bioma: 'selvagens',
    lore: 'Sob o luar verde, algo enorme se mexe. Novos cenários, criaturas e sons nascem aqui.',
    marcos: [
      { id: 'm_7_biomes_bg', marco: 'portais', status: 'feito', titulo: 'Um cenário para cada zona',
        texto: 'Floresta, catacumbas, pântano, cidadela, gelo, abismo e santuário: cada zona com a sua própria paisagem.' },
      { id: 'm_world_boss', marco: 'titan', status: 'feito', titulo: 'Chefe Mundial',
        texto: 'De sexta a domingo, um titã gigante, em uma arena só dele, com uma única barra de vida para todos os jogadores. Some o seu dano ao dos outros e receba o prêmio na segunda-feira.' },
      { id: 'm_pets_25d', marco: 'ninho', status: 'feito', titulo: 'Companheiros de batalha',
        texto: 'Três raposinhas, um corvo, um lobo espectral e dois dragõezinhos para lutar ao seu lado, com bônus leves. A Raposinha de Brasa é sua ao vencer o primeiro Chefe.' },
      { id: 'm_audio_music', marco: 'sino', status: 'depois', titulo: 'Trilha sonora sombria',
        texto: 'Música para explorar e um tema tenso para os chefes, com volume separado para música e efeitos.' },
      { id: 'm_unique_boss_sprites', marco: 'chefes', status: 'depois', titulo: 'Chefes com arte própria',
        texto: 'Cada um dos sete chefes terá uma pintura só sua, para você nunca confundir quem está prestes a te esmagar.' }
    ]
  },
  {
    id: 't3_social', nome: 'Cidade das Guildas', bioma: 'cidade',
    lore: 'Ninguém atravessa Grimhold sozinho. Nesta cidade você encontra aliados e rivais.',
    marcos: [
      { id: 'm_save_servidor', marco: 'vigia', status: 'depois', titulo: 'Heróis conferidos no servidor',
        texto: 'Nível, itens, Torre e dano no Titã passam pela conferência do servidor. É a base para trocar itens, entrar em guildas e disputar temporadas sem injustiça.' },
      { id: 'm_realtime_chat', marco: 'taverna', status: 'depois', titulo: 'Chat na taverna',
        texto: 'Converse com outros jogadores em tempo real. Quando alguém achar um item Mítico, a taverna inteira fica sabendo.' },
      { id: 'm_profile_inspect', marco: 'espelho', status: 'depois', titulo: 'Espie os campeões',
        texto: 'Toque em um herói do ranking para ver equipamentos, conjuntos, gemas e aura, e descobrir como ele chegou lá.' },
      { id: 'm_referral_viral', marco: 'encruzilhada', status: 'depois', titulo: 'Convide um amigo',
        texto: 'Um link só seu para chamar os amigos. Quando o convidado evoluir no jogo, os dois ganham recompensa.' },
      { id: 'm_guilds', marco: 'salao', status: 'depois', titulo: 'Guildas de ofício',
        texto: 'Mercantes, mercenários, ferreiros e caçadores. Cada guilda domina um ofício: uns caçam a matéria-prima, outros forjam as melhores armas e armaduras. Ninguém fará tudo sozinho.' },
      { id: 'm_group_combat', marco: 'grupo', status: 'depois', titulo: 'Combate em grupo',
        texto: 'Junte aliados para lutas que ninguém vence só. O Guerreiro segura os golpes, o Mago causa o maior estrago e o Ladino caça os tesouros. Cada classe faz falta.' }
    ]
  },
  {
    id: 't4_hardening', nome: 'Fortaleza de Obsidiana', bioma: 'obsidiana',
    lore: 'Muralhas forjadas em lava, para um jogo firme, justo e sempre à mão.',
    marcos: [
      { id: 'm_server_pvp', marco: 'duelo', status: 'depois', titulo: 'Duelos ranqueados mais justos',
        texto: 'Depois dos pontos, a luta inteira do ranking passa a ser decidida no servidor. Você também verá quem te atacou enquanto estava fora.' },
      { id: 'm_pwa_mobile', marco: 'monolito', status: 'agora', titulo: 'Grimhold no seu celular',
        texto: 'Instale o jogo na tela inicial e jogue em tela cheia, com botões feitos para o polegar. Agora estamos conferindo a instalação em cada tipo de aparelho.' },
      { id: 'm_admin_panel', marco: 'forja', status: 'depois', titulo: 'Eventos do reino',
        texto: 'Uma sala de comando para a equipe ligar eventos especiais, como fins de semana com XP e drops em dobro.' }
    ]
  },
  {
    id: 't5_seasons', nome: 'Picos da Eternidade', bioma: 'picos',
    lore: 'Além das nuvens, a crônica não termina. Ela recomeça a cada temporada.',
    marcos: [
      { id: 'm_ranking_temporada', marco: 'placares', status: 'depois', titulo: 'Dois rankings',
        texto: 'O ranking geral guarda a história de quem joga desde o começo. O da temporada mostra quanto cada um evoluiu nela, e dá chance a quem chegou agora.' },
      { id: 'm_seasons_loop', marco: 'trofeu', status: 'depois', titulo: 'Novas temporadas',
        texto: 'A cada três meses, passe novo, aura exclusiva e um Hall da Fama para eternizar os campeões de cada temporada.' },
      { id: 'm_paragon', marco: 'escadaria', status: 'feito', titulo: 'Níveis Paragon',
        texto: 'Chegou ao nível máximo? O XP continua valendo. Cada nível Paragon dá um pequeno bônus à sua escolha, e a escada não tem fim.' },
      { id: 'm_new_classes', marco: 'estatuas', status: 'depois', titulo: 'Paladino e Necromante',
        texto: 'Duas novas classes. Uma protege e cura com luz caída. A outra amaldiçoa, drena vida e invoca os mortos.' },
      { id: 'm_growth_engine', marco: 'farol', status: 'depois', titulo: 'A fogueira da comunidade',
        texto: 'Um Discord oficial para reunir os aventureiros, além de vídeos com chefes, novidades e drops raros.' }
    ]
  }
];
