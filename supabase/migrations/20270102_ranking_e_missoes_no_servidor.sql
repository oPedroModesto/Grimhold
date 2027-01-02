-- RANKING E MISSÕES DO PASSE NO SERVIDOR.
--
-- Ranking: o banco abre e encerra cada duelo, calcula os pontos e guarda o histórico em public.pvp_duels.
-- Passe: o progresso das missões fica em public.season_progress, por conta, e a missão só paga com a meta registrada.
--
-- Como aplicar: Supabase, SQL Editor, colar o arquivo inteiro e executar; logo em seguida, publicar o site.
-- Pode ser executado mais de uma vez. Ninguém perde ELO, XP do Passe nem progresso das missões.

BEGIN;

-- Rivais do jogo (NPCs). Par de GameData.rivals em index.html: mude os dois juntos.
CREATE TABLE IF NOT EXISTS public.pvp_npcs (
  id text PRIMARY KEY,
  elo integer NOT NULL,
  power integer NOT NULL
);
INSERT INTO public.pvp_npcs (id, elo, power) VALUES
  ('rv1', 220, 280),
  ('rv2', 420, 520),
  ('rv3', 640, 840),
  ('rv4', 920, 1350),
  ('rv5', 1180, 1950),
  ('rv6', 1480, 2700),
  ('rv7', 1780, 3900),
  ('rv8', 2150, 5400),
  ('rv9', 2520, 7600),
  ('rv10', 2950, 10800),
  ('rv11', 3450, 15200),
  ('rv12', 3980, 21500),
  ('rv13', 4550, 31000),
  ('rv14', 5180, 44000),
  ('rv15', 5900, 68000)
ON CONFLICT (id) DO UPDATE SET elo = EXCLUDED.elo, power = EXCLUDED.power;

-- Um registro por duelo. Serve de limite diário, de contagem das missões e de histórico.
CREATE TABLE IF NOT EXISTS public.pvp_duels (
  id uuid DEFAULT gen_random_uuid() PRIMARY KEY,
  user_id uuid NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
  character_id uuid REFERENCES public.characters(id) ON DELETE SET NULL,
  hero_name text NOT NULL,
  rival_id text,                       -- vazio: amistoso, que não vale ELO
  rival_elo integer,
  rival_power integer,
  my_elo integer NOT NULL,
  my_power integer NOT NULL,
  win_gain integer NOT NULL,           -- o que a vitória vale, decidido na abertura
  lose_cost integer NOT NULL,
  day date NOT NULL,                   -- dia da abertura, no horário de Brasília
  started_at timestamp with time zone DEFAULT now() NOT NULL,
  finished_at timestamp with time zone,
  result text CHECK (result IN ('win', 'loss', 'abandoned')),
  delta integer DEFAULT 0 NOT NULL     -- quanto o ELO mudou de fato
);
CREATE INDEX IF NOT EXISTS idx_pvp_duels_hero_day ON public.pvp_duels USING btree (character_id, day);
CREATE INDEX IF NOT EXISTS idx_pvp_duels_user_day ON public.pvp_duels USING btree (user_id, day);

-- Progresso das missões do Passe, por conta e por dia.
CREATE TABLE IF NOT EXISTS public.season_progress (
  user_id uuid NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
  season_id text NOT NULL,
  day date NOT NULL,
  metric text NOT NULL,
  amount integer NOT NULL CHECK (amount >= 0),
  PRIMARY KEY (user_id, season_id, day, metric)
);

-- Último envio de cada conta: quanto ainda cabe por tipo de progresso e o que foi aceito.
CREATE TABLE IF NOT EXISTS public.season_reports (
  user_id uuid PRIMARY KEY REFERENCES auth.users(id) ON DELETE CASCADE,
  batch uuid NOT NULL,
  accepted jsonb NOT NULL,
  room jsonb NOT NULL,
  reported_at timestamp with time zone NOT NULL
);

-- Ninguém lê nem escreve direto nas tabelas: tudo passa pelas funções abaixo.
ALTER TABLE public.pvp_npcs ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.pvp_duels ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.season_progress ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.season_reports ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON TABLE public.pvp_npcs, public.pvp_duels, public.season_progress, public.season_reports FROM PUBLIC, anon, authenticated, service_role;
GRANT ALL ON TABLE public.pvp_npcs, public.pvp_duels, public.season_progress, public.season_reports TO service_role;

-- Missões de nível e de andar também pedem um mínimo de inimigos ou andares vencidos na temporada.
-- Os mínimos ficam bem abaixo do que qualquer jogador precisa para chegar lá.
ALTER TABLE public.season_missions ADD COLUMN IF NOT EXISTS gate_metric text;
ALTER TABLE public.season_missions ADD COLUMN IF NOT EXISTS gate_amount integer;

-- O ELO só muda pelas funções de duelo (ou pelo SQL Editor). O que o jogo mandar no save é trocado pelo valor do banco.
CREATE OR REPLACE FUNCTION public.guard_character_elo()
 RETURNS trigger
 LANGUAGE plpgsql
 SET search_path TO ''
AS $function$
BEGIN
  IF current_user IN ('anon', 'authenticated') THEN
    NEW.elo := CASE WHEN TG_OP = 'UPDATE' THEN OLD.elo ELSE 150 END;
  END IF;
  IF jsonb_typeof(NEW.save_data->'ranking') = 'object' THEN
    NEW.save_data := jsonb_set(NEW.save_data, '{ranking,elo}', to_jsonb(NEW.elo));
  END IF;
  RETURN NEW;
END;
$function$
;
DROP TRIGGER IF EXISTS trg_characters_elo_era ON public.characters;
DROP FUNCTION IF EXISTS public.enforce_elo_era();
DROP TRIGGER IF EXISTS trg_characters_elo_guard ON public.characters;
CREATE TRIGGER trg_characters_elo_guard BEFORE INSERT OR UPDATE ON public.characters FOR EACH ROW EXECUTE FUNCTION public.guard_character_elo();

-- Pontos por vencer. Par de RankingSystem.duelReward e BALANCE.ELO_* em index.html: mude os dois juntos.
CREATE OR REPLACE FUNCTION public.pvp_win_gain(p_my_elo integer, p_my_power integer, p_rival_elo integer, p_rival_power integer, p_wins_today integer)
 RETURNS integer
 LANGUAGE plpgsql
 IMMUTABLE
 SET search_path TO ''
AS $function$
DECLARE
  v_leagues CONSTANT INTEGER[] := ARRAY[0, 400, 900, 1500, 2200, 3000, 4000, 5200];
  v_elo NUMERIC := LEAST(120, 30 * (1 + (p_rival_elo - p_my_elo) / 300.0));
  v_power NUMERIC := LEAST(1, GREATEST(0, (2.5 - p_my_power::numeric / GREATEST(1, p_rival_power)) / 1.25));
  v_repeat NUMERIC := COALESCE((ARRAY[1, 0.5, 0.25])[p_wins_today + 1], 0);
BEGIN
  IF (SELECT COUNT(*) FROM unnest(v_leagues) l WHERE l <= p_rival_elo) < (SELECT COUNT(*) FROM unnest(v_leagues) l WHERE l <= p_my_elo) THEN RETURN 0; END IF;
  IF v_elo <= 0 THEN RETURN 0; END IF;
  IF p_rival_elo > p_my_elo THEN v_power := GREATEST(0.25, v_power); END IF;
  RETURN ROUND(v_elo * v_power * v_repeat);
END;
$function$
;

-- Encerra um duelo aberto e aplica o resultado no ELO. Uso interno.
CREATE OR REPLACE FUNCTION public.pvp_settle(p_duel_id uuid, p_result text)
 RETURNS integer
 LANGUAGE plpgsql
 SET search_path TO ''
AS $function$
DECLARE
  v_duel public.pvp_duels%ROWTYPE;
  v_old INTEGER;
  v_new INTEGER;
BEGIN
  SELECT * INTO v_duel FROM public.pvp_duels WHERE id = p_duel_id AND finished_at IS NULL FOR UPDATE;
  IF v_duel.id IS NULL THEN RETURN 0; END IF;
  SELECT elo INTO v_old FROM public.characters WHERE id = v_duel.character_id FOR UPDATE;
  v_new := LEAST(15000, GREATEST(0, v_old + CASE WHEN p_result = 'win' THEN v_duel.win_gain ELSE -v_duel.lose_cost END));
  IF v_new <> v_old THEN UPDATE public.characters SET elo = v_new WHERE id = v_duel.character_id; END IF;
  UPDATE public.pvp_duels SET finished_at = NOW(), result = p_result, delta = COALESCE(v_new - v_old, 0) WHERE id = p_duel_id;
  RETURN COALESCE(v_new - v_old, 0);
END;
$function$
;

-- Abre um duelo. p_rival_id: 'rv1' (NPC), 'cloud_<id>' (jogador) ou 'amistoso' (amigo ou outro herói da conta).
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
    v_cost := LEAST(25, FLOOR(v_hero.elo * 0.03));
  END IF;
  INSERT INTO public.pvp_duels (user_id, character_id, hero_name, rival_id, rival_elo, rival_power, my_elo, my_power, win_gain, lose_cost, day)
  VALUES (v_uid, v_hero.id, v_hero.name, CASE WHEN NOT v_friendly THEN p_rival_id END, v_rival_elo, v_rival_power, v_hero.elo, v_hero.power, v_gain, v_cost, v_day)
  RETURNING id INTO v_id;
  RETURN jsonb_build_object('duel_id', v_id, 'elo', v_hero.elo, 'gain', v_gain, 'loss', v_cost, 'wins_today', v_wins,
    'rival_elo', v_rival_elo, 'rival_power', v_rival_power, 'abandoned', v_left);
END;
$function$
;

CREATE OR REPLACE FUNCTION public.finish_pvp_duel(p_duel_id uuid, p_won boolean)
 RETURNS jsonb
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO ''
AS $function$
DECLARE
  v_uid UUID := auth.uid();
  v_duel public.pvp_duels%ROWTYPE;
BEGIN
  IF v_uid IS NULL THEN RAISE EXCEPTION 'Não autenticado'; END IF;
  PERFORM pg_advisory_xact_lock(hashtextextended('pvp:' || v_uid::text, 0));
  SELECT * INTO v_duel FROM public.pvp_duels WHERE id = p_duel_id AND user_id = v_uid;
  IF v_duel.id IS NULL THEN RAISE EXCEPTION 'Duelo não encontrado.'; END IF;
  -- Reenvio do mesmo duelo (conexão que caiu) devolve o resultado já gravado.
  IF v_duel.finished_at IS NULL THEN
    IF NOW() < v_duel.started_at + interval '2 seconds' THEN RAISE EXCEPTION 'Duelo rápido demais.'; END IF;
    PERFORM public.pvp_settle(p_duel_id, CASE WHEN NOW() > v_duel.started_at + interval '1 day' THEN 'abandoned' WHEN p_won THEN 'win' ELSE 'loss' END);
    SELECT * INTO v_duel FROM public.pvp_duels WHERE id = p_duel_id;
  END IF;
  RETURN jsonb_build_object('result', v_duel.result, 'delta', v_duel.delta,
    'elo', (SELECT c.elo FROM public.characters c WHERE c.id = v_duel.character_id),
    'progress', public.season_progress_summary(v_uid, (SELECT e.season_id FROM public.account_entitlements e WHERE e.user_id = v_uid)));
END;
$function$
;

-- Progresso da conta: {"kills": {"daily": 3, "weekly": 40, "season": 900}, ...}
CREATE OR REPLACE FUNCTION public.season_progress_summary(p_user uuid, p_season text)
 RETURNS jsonb
 LANGUAGE sql
 STABLE
 SET search_path TO ''
AS $function$
  WITH datas AS (
    SELECT (NOW() AT TIME ZONE 'America/Sao_Paulo')::date AS hoje, date_trunc('week', NOW() AT TIME ZONE 'America/Sao_Paulo')::date AS semana,
      (SELECT (s.starts_at AT TIME ZONE 'America/Sao_Paulo')::date FROM public.seasons s WHERE s.id = p_season) AS inicio
  ), linhas AS (
    SELECT p.metric, p.day, p.amount FROM public.season_progress p WHERE p.user_id = p_user AND p.season_id = p_season
    UNION ALL
    SELECT 'pvp', d.day, 1 FROM public.pvp_duels d, datas WHERE d.user_id = p_user AND d.result = 'win' AND d.day >= datas.inicio
    UNION ALL
    SELECT 'days', v.day, 1 FROM public.player_days v, datas WHERE v.user_id = p_user AND v.day >= datas.inicio
  ), somas AS (
    SELECT l.metric, COALESCE(SUM(l.amount) FILTER (WHERE l.day = datas.hoje), 0) AS d,
      COALESCE(SUM(l.amount) FILTER (WHERE l.day >= datas.semana), 0) AS w, SUM(l.amount) AS t
    FROM linhas l, datas GROUP BY l.metric
  )
  SELECT COALESCE(jsonb_object_agg(metric, jsonb_build_object('daily', d, 'weekly', w, 'season', t)), '{}'::jsonb) FROM somas
$function$
;

CREATE OR REPLACE FUNCTION public.season_progress_value(p_summary jsonb, p_metric text, p_kind text)
 RETURNS integer
 LANGUAGE sql
 IMMUTABLE
 SET search_path TO ''
AS $function$ SELECT COALESCE((p_summary#>>ARRAY[p_metric, p_kind])::integer, 0) $function$
;

-- Recebe o que o jogador fez desde o último envio e aceita só o que cabe no tempo que passou.
-- O jogo guarda o que não coube e manda de novo depois. Duelos e dias jogados não entram: o servidor já os conta.
CREATE OR REPLACE FUNCTION public.report_season_progress(p_batch uuid, p_counts jsonb)
 RETURNS jsonb
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO ''
AS $function$
DECLARE
  v_uid UUID := auth.uid();
  v_season TEXT;
  v_day DATE := (NOW() AT TIME ZONE 'America/Sao_Paulo')::date;
  v_last public.season_reports%ROWTYPE;
  v_lim RECORD;
  v_asked INTEGER;
  v_room NUMERIC;
  v_ok INTEGER;
  v_rooms JSONB := '{}';
  v_accepted JSONB := '{}';
BEGIN
  IF v_uid IS NULL THEN RAISE EXCEPTION 'Não autenticado'; END IF;
  IF p_batch IS NULL OR jsonb_typeof(p_counts) IS DISTINCT FROM 'object' THEN RAISE EXCEPTION 'Envio inválido.'; END IF;
  INSERT INTO public.account_entitlements (user_id) VALUES (v_uid) ON CONFLICT (user_id) DO NOTHING;
  SELECT season_id INTO v_season FROM public.account_entitlements WHERE user_id = v_uid FOR UPDATE;
  SELECT * INTO v_last FROM public.season_reports WHERE user_id = v_uid;

  -- Reenvio do mesmo lote (conexão que caiu) não soma de novo.
  IF v_last.batch IS DISTINCT FROM p_batch THEN
    FOR v_lim IN SELECT * FROM (VALUES ('kills', 6000, 12000), ('bosses', 600, 1200), ('tower', 3000, 6000), ('forge', 600, 600), ('contracts', 60, 60)) AS l(metric, per_hour, per_day) LOOP
      -- Cabe até uma hora de progresso acumulado; conta nova começa com dez minutos.
      v_room := LEAST(v_lim.per_hour, COALESCE((v_last.room->>v_lim.metric)::numeric, v_lim.per_hour / 6.0)
        + v_lim.per_hour * COALESCE(EXTRACT(epoch FROM NOW() - v_last.reported_at), 0) / 3600);
      v_asked := CASE WHEN jsonb_typeof(p_counts->v_lim.metric) = 'number' THEN LEAST(GREATEST((p_counts->>v_lim.metric)::numeric, 0), 1000000)::integer ELSE 0 END;
      v_ok := LEAST(v_asked, FLOOR(v_room)::integer, GREATEST(0, v_lim.per_day - COALESCE((SELECT p.amount FROM public.season_progress p
        WHERE p.user_id = v_uid AND p.season_id = v_season AND p.day = v_day AND p.metric = v_lim.metric), 0)));
      IF v_ok > 0 THEN
        INSERT INTO public.season_progress AS p (user_id, season_id, day, metric, amount) VALUES (v_uid, v_season, v_day, v_lim.metric, v_ok)
        ON CONFLICT (user_id, season_id, day, metric) DO UPDATE SET amount = p.amount + EXCLUDED.amount;
      END IF;
      v_accepted := v_accepted || jsonb_build_object(v_lim.metric, v_ok);
      v_rooms := v_rooms || jsonb_build_object(v_lim.metric, ROUND(v_room - v_ok, 3));
    END LOOP;
    INSERT INTO public.season_reports (user_id, batch, accepted, room, reported_at) VALUES (v_uid, p_batch, v_accepted, v_rooms, NOW())
    ON CONFLICT (user_id) DO UPDATE SET batch = EXCLUDED.batch, accepted = EXCLUDED.accepted, room = EXCLUDED.room, reported_at = EXCLUDED.reported_at;
  ELSE
    v_accepted := v_last.accepted;
  END IF;
  RETURN jsonb_build_object('accepted', v_accepted, 'progress', public.season_progress_summary(v_uid, v_season));
END;
$function$
;

CREATE OR REPLACE FUNCTION public.complete_season_missions(p_ids text[])
 RETURNS jsonb
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO ''
AS $function$
DECLARE
  v_uid UUID := auth.uid();
  v_ent public.account_entitlements%ROWTYPE;
  v_xp INTEGER;
  v_done JSONB;
  v_prog JSONB;
BEGIN
  IF v_uid IS NULL THEN RAISE EXCEPTION 'Não autenticado'; END IF;
  INSERT INTO public.account_entitlements (user_id) VALUES (v_uid) ON CONFLICT (user_id) DO NOTHING;
  SELECT * INTO v_ent FROM public.account_entitlements WHERE user_id = v_uid FOR UPDATE;

  v_prog := public.season_progress_summary(v_uid, v_ent.season_id);

  -- Cada missão vale uma vez por dia, semana ou temporada. As que não valem agora são ignoradas.
  -- Nível e andar da Torre são conferidos no herói salvo na nuvem; o resto, no progresso registrado no servidor.
  WITH novas AS (
    INSERT INTO public.season_mission_claims (user_id, season_id, mission_id, period)
    SELECT v_uid, m.season_id, m.id, public.season_mission_period(m.kind)
    FROM public.season_missions m JOIN public.seasons s ON s.id = m.season_id
    WHERE m.season_id = v_ent.season_id AND m.id = ANY(p_ids)
      AND NOW() >= s.starts_at AND NOW() < s.ends_at
      AND (m.week_parity IS NULL OR m.week_parity = MOD(EXTRACT(week FROM NOW() AT TIME ZONE 'America/Sao_Paulo')::integer, 2))
      AND (m.metric IN ('level', 'tower_floor') OR public.season_progress_value(v_prog, m.metric, m.kind) >= m.target)
      AND (m.gate_metric IS NULL OR public.season_progress_value(v_prog, m.gate_metric, 'season') >= m.gate_amount)
      AND (m.metric <> 'level' OR EXISTS (SELECT 1 FROM public.characters c WHERE c.user_id = v_uid AND (c.level >= m.target OR c.rebirths > 0)))
      AND (m.metric <> 'tower_floor' OR EXISTS (SELECT 1 FROM public.characters c WHERE c.user_id = v_uid AND c.max_tower_floor >= m.target))
    ON CONFLICT DO NOTHING
    RETURNING season_id, mission_id, period
  )
  SELECT COALESCE(SUM(m.xp), 0)::integer, COALESCE(jsonb_agg(jsonb_build_object('id', n.mission_id, 'period', n.period)), '[]'::jsonb)
    INTO v_xp, v_done
    FROM novas n JOIN public.season_missions m ON m.season_id = n.season_id AND m.id = n.mission_id;

  UPDATE public.account_entitlements SET season_xp = LEAST(season_xp + v_xp, 60000) WHERE user_id = v_uid RETURNING * INTO v_ent;
  RETURN jsonb_build_object('entitlements', to_jsonb(v_ent), 'completed', v_done, 'xp', v_xp);
END;
$function$
;

CREATE OR REPLACE FUNCTION public.get_my_monetization_state()
 RETURNS jsonb
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO ''
AS $function$
DECLARE
  v_uid UUID := auth.uid();
  v_ent public.account_entitlements%ROWTYPE;
  v_claims JSONB;
BEGIN
  IF v_uid IS NULL THEN RAISE EXCEPTION 'Não autenticado'; END IF;
  INSERT INTO public.account_entitlements (user_id) VALUES (v_uid) ON CONFLICT (user_id) DO NOTHING;
  SELECT * INTO v_ent FROM public.account_entitlements WHERE user_id = v_uid;
  SELECT COALESCE(jsonb_agg(jsonb_build_object('tier', tier, 'track', track)), '[]'::jsonb)
    INTO v_claims FROM public.season_pass_claims WHERE user_id = v_uid AND season_id = v_ent.season_id;
  RETURN jsonb_build_object('entitlements', to_jsonb(v_ent), 'season_claims', v_claims, 'mission_progress', public.season_progress_summary(v_uid, v_ent.season_id), 'server_now', NOW(),
    'season', (SELECT to_jsonb(s) FROM public.seasons s WHERE s.id = v_ent.season_id),
    'missions', (SELECT COALESCE(jsonb_agg(to_jsonb(m) || jsonb_build_object('period', public.season_mission_period(m.kind)) ORDER BY m.sort_order), '[]'::jsonb)
      FROM public.season_missions m WHERE m.season_id = v_ent.season_id
        AND (m.week_parity IS NULL OR m.week_parity = MOD(EXTRACT(week FROM NOW() AT TIME ZONE 'America/Sao_Paulo')::integer, 2))),
    'mission_claims', (SELECT COALESCE(jsonb_agg(jsonb_build_object('id', c.mission_id, 'period', c.period)), '[]'::jsonb)
      FROM public.season_mission_claims c WHERE c.user_id = v_uid AND c.season_id = v_ent.season_id));
END;
$function$
;

REVOKE ALL ON ROUTINE public.guard_character_elo(), public.pvp_win_gain(integer, integer, integer, integer, integer), public.pvp_settle(uuid, text), public.start_pvp_duel(text, text), public.finish_pvp_duel(uuid, boolean), public.season_progress_summary(uuid, text), public.season_progress_value(jsonb, text, text), public.report_season_progress(uuid, jsonb) FROM PUBLIC, anon, authenticated, service_role;
GRANT EXECUTE ON ROUTINE public.start_pvp_duel(text, text), public.finish_pvp_duel(uuid, boolean), public.report_season_progress(uuid, jsonb) TO authenticated, service_role;

UPDATE public.season_missions m SET gate_metric = g.metric, gate_amount = g.amount
FROM (VALUES ('s_level_10', 'kills', 30), ('s_level_20', 'kills', 150), ('s_level_30', 'kills', 400), ('s_level_40', 'kills', 1000),
  ('s_level_50', 'kills', 2000), ('s_level_60', 'kills', 3000), ('s_level_70', 'kills', 5000), ('s_tower', 'tower', 25)) AS g(id, metric, amount)
WHERE m.id = g.id AND m.season_id = 's1_cinzas';

-- Traz para o servidor o progresso que estava no save de cada herói. Só na primeira vez.
DO $do$
BEGIN
  IF EXISTS (SELECT 1 FROM public.season_progress) THEN RETURN; END IF;
  WITH datas AS (
    SELECT (NOW() AT TIME ZONE 'America/Sao_Paulo')::date AS hoje, date_trunc('week', NOW() AT TIME ZONE 'America/Sao_Paulo')::date AS semana
  ), herois AS (
    SELECT c.user_id, c.save_data, c.save_data->'seasonTrack' AS t FROM public.characters c WHERE jsonb_typeof(c.save_data->'seasonTrack') = 'object'
  ), valores AS (
    SELECT h.user_id, h.t->>'seasonId' AS season_id, k.metric,
      CASE WHEN jsonb_typeof(h.t#>ARRAY['total', k.metric]) = 'number' THEN LEAST(GREATEST((h.t#>>ARRAY['total', k.metric])::numeric, 0), 20000) ELSE 0 END AS total,
      CASE WHEN h.t->>'weekKey' = datas.semana::text AND jsonb_typeof(h.t#>ARRAY['week', k.metric]) = 'number' THEN LEAST(GREATEST((h.t#>>ARRAY['week', k.metric])::numeric, 0), 20000) ELSE 0 END AS semana_,
      COALESCE((SELECT LEAST(GREATEST((x->>'progress')::numeric, 0), 25) FROM jsonb_array_elements(CASE WHEN jsonb_typeof(h.save_data#>'{daily,contracts,tasks}') = 'array' THEN h.save_data#>'{daily,contracts,tasks}' ELSE '[]' END) x
        WHERE h.save_data#>>'{daily,contracts,date}' = datas.hoje::text AND x->>'id' = k.task AND jsonb_typeof(x->'progress') = 'number' LIMIT 1), 0) AS dia
    FROM herois h, datas, (VALUES ('kills', 'd_kills'), ('bosses', 'd_boss'), ('forge', 'd_forge'), ('pvp', 'd_pvp'), ('tower', NULL), ('contracts', NULL)) AS k(metric, task)
  ), linhas AS (
    SELECT user_id, season_id, metric, datas.hoje AS day, dia AS amount FROM valores, datas
    UNION ALL SELECT user_id, season_id, metric, datas.semana, GREATEST(0, semana_ - dia) FROM valores, datas
    UNION ALL SELECT user_id, season_id, metric, datas.semana - 1, GREATEST(0, total - GREATEST(semana_, dia)) FROM valores, datas
  )
  INSERT INTO public.season_progress (user_id, season_id, day, metric, amount)
  SELECT user_id, season_id, day, metric, SUM(amount)::integer FROM linhas WHERE season_id IS NOT NULL GROUP BY 1, 2, 3, 4 HAVING SUM(amount) > 0;
END
$do$;

COMMIT;

-- Conferência: 15 rivais, 8 missões com mínimo e o progresso trazido dos saves.
SELECT (SELECT COUNT(*) FROM public.pvp_npcs) AS rivais, (SELECT COUNT(*) FROM public.season_missions WHERE gate_metric IS NOT NULL) AS missoes_com_minimo,
  (SELECT COUNT(DISTINCT user_id) FROM public.season_progress) AS contas_com_progresso, (SELECT MAX(elo) FROM public.characters) AS maior_elo;
