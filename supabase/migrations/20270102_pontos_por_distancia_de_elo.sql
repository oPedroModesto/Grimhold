-- Pontos do Ranking pela distância de ELO, na vitória e na derrota. Na mesma liga a força não reduz os pontos.
-- Como aplicar: depois de 20270102_ranking_e_missoes_no_servidor.sql, colar no SQL Editor do Supabase, executar e publicar o site.
-- Só troca o cálculo dos próximos duelos: não muda o ELO de ninguém.

-- Pontos por vencer. Par de RankingSystem.duelReward e BALANCE.ELO_* em index.html: mude os dois juntos.
-- Curva de Elo (escala 400): 30 contra um rival de mesmo ELO, até 60 contra um muito acima. Liga menor não vale nada.
-- Na mesma liga a força não conta. De liga maior, a força reduz, mas nunca abaixo de um rival de mesmo ELO.
CREATE OR REPLACE FUNCTION public.pvp_win_gain(p_my_elo integer, p_my_power integer, p_rival_elo integer, p_rival_power integer, p_wins_today integer)
 RETURNS integer
 LANGUAGE plpgsql
 IMMUTABLE
 SET search_path TO ''
AS $function$
DECLARE
  v_leagues CONSTANT INTEGER[] := ARRAY[0, 400, 900, 1500, 2200, 3000, 4000, 5200];
  v_mine INTEGER := (SELECT COUNT(*) FROM unnest(v_leagues) l WHERE l <= p_my_elo);
  v_rival INTEGER := (SELECT COUNT(*) FROM unnest(v_leagues) l WHERE l <= p_rival_elo);
  v_points NUMERIC := 60 / (1 + power(10::float8, (p_my_elo - p_rival_elo) / 400.0::float8));
  v_repeat NUMERIC := COALESCE((ARRAY[1, 0.5, 0.25])[p_wins_today + 1], 0);
BEGIN
  IF v_rival < v_mine THEN RETURN 0; END IF;
  IF v_rival = v_mine THEN
    v_points := GREATEST(10, v_points);
  ELSE
    v_points := GREATEST(30, v_points * LEAST(1, GREATEST(0, (2.5 - p_my_power::numeric / GREATEST(1, p_rival_power)) / 1.25)));
  END IF;
  RETURN ROUND(v_points * v_repeat);
END;
$function$
;

-- Pontos perdidos na derrota. Par de RankingSystem.duelLoss em index.html: mude os dois juntos.
-- Mesma curva: 20 contra um rival de mesmo ELO, até 40 contra um muito abaixo. Nunca mais que 3% do ELO, para proteger quem está começando.
CREATE OR REPLACE FUNCTION public.pvp_lose_cost(p_my_elo integer, p_rival_elo integer)
 RETURNS integer
 LANGUAGE sql
 IMMUTABLE
 SET search_path TO ''
AS $function$
  SELECT LEAST(FLOOR(p_my_elo * 0.03), ROUND((40 / (1 + power(10::float8, (p_rival_elo - p_my_elo) / 400.0::float8)))::numeric))::integer;
$function$
;

CREATE OR REPLACE FUNCTION public.start_pvp_duel(p_slot_id text, p_rival_id text)
 RETURNS jsonb
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO ''
AS $function$
DECLARE
  v_uid UUID := auth.uid();
  v_hero public.characters%ROWTYPE;
  v_day DATE := (NOW() AT TIME ZONE 'America/Sao_Paulo')::date;
  v_friendly BOOLEAN := p_rival_id = 'amistoso';
  v_rival_elo INTEGER;
  v_rival_power INTEGER;
  v_owner UUID;
  v_open UUID;
  v_wins INTEGER := 0;
  v_gain INTEGER := 0;
  v_cost INTEGER := 0;
  v_left INTEGER := 0;
  v_id UUID;
BEGIN
  IF v_uid IS NULL THEN RAISE EXCEPTION 'Não autenticado'; END IF;
  -- Uma conta por vez, para dois cliques ou duas abas não passarem do limite do dia.
  PERFORM pg_advisory_xact_lock(hashtextextended('pvp:' || v_uid::text, 0));
  IF NOT EXISTS (SELECT 1 FROM public.characters WHERE user_id = v_uid AND slot_id = p_slot_id) THEN RAISE EXCEPTION 'Salve o seu herói na nuvem antes de duelar.'; END IF;

  IF NOT v_friendly THEN
    IF p_rival_id LIKE 'cloud\_%' THEN
      SELECT c.elo, c.power, c.user_id INTO v_rival_elo, v_rival_power, v_owner FROM public.characters c WHERE c.id::text = substr(p_rival_id, 7);
      IF v_owner = v_uid THEN RAISE EXCEPTION 'Duelos entre heróis da mesma conta são amistosos.'; END IF;
    ELSE
      SELECT n.elo, n.power INTO v_rival_elo, v_rival_power FROM public.pvp_npcs n WHERE n.id = p_rival_id;
    END IF;
    IF v_rival_elo IS NULL THEN RAISE EXCEPTION 'Este rival não está mais no Ranking. Atualize a lista.'; END IF;
  END IF;

  -- Duelo aberto e não terminado conta como derrota
  FOR v_open IN SELECT d.id FROM public.pvp_duels d WHERE d.user_id = v_uid AND d.finished_at IS NULL LOOP
    v_left := v_left + public.pvp_settle(v_open, 'abandoned');
  END LOOP;

  SELECT * INTO v_hero FROM public.characters WHERE user_id = v_uid AND slot_id = p_slot_id;
  IF NOT v_friendly THEN
    SELECT COUNT(*) INTO v_wins FROM public.pvp_duels d
      WHERE d.character_id = v_hero.id AND d.day = v_day AND d.rival_id = p_rival_id AND d.result = 'win' AND d.win_gain > 0;
    v_gain := public.pvp_win_gain(v_hero.elo, v_hero.power, v_rival_elo, v_rival_power, v_wins);
    v_cost := public.pvp_lose_cost(v_hero.elo, v_rival_elo);
  END IF;
  INSERT INTO public.pvp_duels (user_id, character_id, hero_name, rival_id, rival_elo, rival_power, my_elo, my_power, win_gain, lose_cost, day)
  VALUES (v_uid, v_hero.id, v_hero.name, CASE WHEN NOT v_friendly THEN p_rival_id END, v_rival_elo, v_rival_power, v_hero.elo, v_hero.power, v_gain, v_cost, v_day)
  RETURNING id INTO v_id;
  RETURN jsonb_build_object('duel_id', v_id, 'elo', v_hero.elo, 'gain', v_gain, 'loss', v_cost, 'wins_today', v_wins,
    'rival_elo', v_rival_elo, 'rival_power', v_rival_power, 'abandoned', v_left);
END;
$function$
;
-- CREATE OR REPLACE mantém as permissões das funções que já existem; repetido aqui por segurança.
REVOKE ALL ON ROUTINE public.pvp_win_gain(integer, integer, integer, integer, integer) FROM PUBLIC, anon, authenticated, service_role;
REVOKE ALL ON ROUTINE public.pvp_lose_cost(integer, integer) FROM PUBLIC, anon, authenticated, service_role;
REVOKE ALL ON ROUTINE public.start_pvp_duel(text, text) FROM PUBLIC, anon;
GRANT EXECUTE ON ROUTINE public.start_pvp_duel(text, text) TO authenticated;

-- Conferência: 30 (mesmo ELO, rival 10 vezes mais fraco), 0 (liga menor), 30 (liga maior, rival fraco), 15 (segunda vitória do dia), 4 (derrota com 150 de ELO), 20 (derrota com 1000 contra 1000).
SELECT public.pvp_win_gain(150, 5000, 150, 500, 0) AS mesma_liga, public.pvp_win_gain(950, 500, 850, 500, 0) AS liga_menor,
  public.pvp_win_gain(390, 5000, 410, 500, 0) AS liga_maior, public.pvp_win_gain(150, 5000, 150, 500, 1) AS segunda_vitoria,
  public.pvp_lose_cost(150, 150) AS derrota_bronze, public.pvp_lose_cost(1000, 1000) AS derrota_ouro;
