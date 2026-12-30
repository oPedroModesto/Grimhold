-- Passe de Temporada de 3 meses, com XP vindo só de missões diárias, semanais e da temporada.
-- Antes cada monstro dava XP e o passe inteiro acabava em menos de uma hora de Auto.
--
-- Como aplicar: Supabase, SQL Editor, colar o arquivo inteiro e executar ANTES de publicar o site.
-- Pode ser executado mais de uma vez. Ninguém perde nível: o XP de cada conta é convertido para o mesmo nível na curva nova.
--
-- Fim da temporada: UPDATE public.seasons SET ends_at = '...' WHERE id = 's1_cinzas';
-- Missões: a lista fica em public.season_missions. Rodar este arquivo de novo volta a lista ao padrão abaixo.

BEGIN;

-- Converte o XP antigo (500 por nível) uma única vez, na criação da tabela de temporadas
DO $$
DECLARE
  v_levels CONSTANT INTEGER[] := ARRAY[0, 700, 2050, 3750, 5800, 8100, 10650, 13400, 16400, 19550, 22900, 26450, 30100, 33950, 37950, 42100, 46350, 50800, 55350, 60000];
BEGIN
  IF to_regclass('public.seasons') IS NULL THEN
    UPDATE public.account_entitlements SET season_xp = v_levels[LEAST(20, 1 + season_xp / 500)] WHERE season_xp > 0;
  END IF;
END $$;

CREATE TABLE IF NOT EXISTS public.seasons (
  id text NOT NULL,
  name text NOT NULL,
  starts_at timestamp with time zone NOT NULL,
  ends_at timestamp with time zone NOT NULL,
  CONSTRAINT seasons_pkey PRIMARY KEY (id),
  CONSTRAINT seasons_period_check CHECK ((ends_at > starts_at))
);

CREATE TABLE IF NOT EXISTS public.season_missions (
  id text NOT NULL,
  season_id text NOT NULL,
  kind text NOT NULL,
  title text NOT NULL,
  metric text NOT NULL,
  target integer NOT NULL,
  xp integer NOT NULL,
  week_parity integer,
  sort_order integer DEFAULT 0 NOT NULL,
  CONSTRAINT season_missions_pkey PRIMARY KEY (season_id, id),
  CONSTRAINT season_missions_kind_check CHECK ((kind = ANY (ARRAY['daily'::text, 'weekly'::text, 'season'::text]))),
  CONSTRAINT season_missions_season_id_fkey FOREIGN KEY (season_id) REFERENCES public.seasons(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS public.season_mission_claims (
  user_id uuid NOT NULL,
  season_id text NOT NULL,
  mission_id text NOT NULL,
  period text NOT NULL,
  claimed_at timestamp with time zone DEFAULT now() NOT NULL,
  CONSTRAINT season_mission_claims_pkey PRIMARY KEY (user_id, season_id, mission_id, period),
  CONSTRAINT season_mission_claims_user_id_fkey FOREIGN KEY (user_id) REFERENCES auth.users(id) ON DELETE CASCADE
);

ALTER TABLE public.seasons ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.season_missions ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.season_mission_claims ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS seasons_public_read ON public.seasons;
DROP POLICY IF EXISTS season_missions_public_read ON public.season_missions;
DROP POLICY IF EXISTS season_mission_claims_select_own ON public.season_mission_claims;
CREATE POLICY seasons_public_read ON public.seasons AS PERMISSIVE FOR SELECT TO anon, authenticated USING (true);
CREATE POLICY season_missions_public_read ON public.season_missions AS PERMISSIVE FOR SELECT TO anon, authenticated USING (true);
CREATE POLICY season_mission_claims_select_own ON public.season_mission_claims AS PERMISSIVE FOR SELECT TO authenticated USING ((( SELECT auth.uid() AS uid) = user_id));
REVOKE ALL ON TABLE public.seasons, public.season_missions, public.season_mission_claims FROM PUBLIC, anon, authenticated;
GRANT SELECT ON TABLE public.seasons, public.season_missions TO anon, authenticated;
GRANT SELECT ON TABLE public.season_mission_claims TO authenticated;
GRANT ALL ON TABLE public.seasons, public.season_missions, public.season_mission_claims TO service_role;

INSERT INTO public.seasons (id, name, starts_at, ends_at)
VALUES ('s1_cinzas', 'Temporada 1: Cinzas Eternas', '2026-12-30 00:00-03', '2027-04-01 00:00-03')
ON CONFLICT (id) DO NOTHING;

-- week_parity: NULL aparece toda semana; 0 e 1 se revezam em semanas pares e ímpares
INSERT INTO public.season_missions (id, season_id, kind, title, metric, target, xp, week_parity, sort_order) VALUES
  ('d_kills', 's1_cinzas', 'daily', 'Derrote 25 inimigos', 'kills', 25, 100, NULL, 1),
  ('d_boss', 's1_cinzas', 'daily', 'Derrote 2 Chefes ou Guardiões', 'bosses', 2, 100, NULL, 2),
  ('d_forge', 's1_cinzas', 'daily', 'Forje, aprimore ou reforje 2 itens', 'forge', 2, 100, NULL, 3),
  ('d_pvp', 's1_cinzas', 'daily', 'Vença 1 duelo na Arena', 'pvp', 1, 100, NULL, 4),
  ('w_kills', 's1_cinzas', 'weekly', 'Derrote 1.500 inimigos', 'kills', 1500, 400, NULL, 5),
  ('w_boss', 's1_cinzas', 'weekly', 'Derrote 8 Chefes ou Guardiões', 'bosses', 8, 400, NULL, 6),
  ('w_contracts', 's1_cinzas', 'weekly', 'Resgate 10 contratos da Guilda', 'contracts', 10, 400, NULL, 7),
  ('w_pvp', 's1_cinzas', 'weekly', 'Vença 5 duelos na Arena', 'pvp', 5, 400, 0, 8),
  ('w_days', 's1_cinzas', 'weekly', 'Jogue em 4 dias diferentes', 'days', 4, 400, 0, 9),
  ('w_forge', 's1_cinzas', 'weekly', 'Forje, aprimore ou reforje 10 itens', 'forge', 10, 400, 1, 10),
  ('w_tower', 's1_cinzas', 'weekly', 'Vença 10 andares da Torre', 'tower', 10, 400, 1, 11),
  ('s_level_10', 's1_cinzas', 'season', 'Alcance o nível 10', 'level', 10, 1000, NULL, 12),
  ('s_level_20', 's1_cinzas', 'season', 'Alcance o nível 20', 'level', 20, 1500, NULL, 13),
  ('s_level_30', 's1_cinzas', 'season', 'Alcance o nível 30', 'level', 30, 2000, NULL, 14),
  ('s_level_40', 's1_cinzas', 'season', 'Alcance o nível 40', 'level', 40, 2500, NULL, 15),
  ('s_level_50', 's1_cinzas', 'season', 'Alcance o nível 50', 'level', 50, 3000, NULL, 16),
  ('s_level_60', 's1_cinzas', 'season', 'Alcance o nível 60', 'level', 60, 3500, NULL, 17),
  ('s_level_70', 's1_cinzas', 'season', 'Alcance o nível 70', 'level', 70, 4500, NULL, 18),
  ('s_kills', 's1_cinzas', 'season', 'Derrote 20.000 inimigos na temporada', 'kills', 20000, 2000, NULL, 19),
  ('s_boss', 's1_cinzas', 'season', 'Derrote 60 Chefes ou Guardiões na temporada', 'bosses', 60, 2000, NULL, 20),
  ('s_tower', 's1_cinzas', 'season', 'Alcance o andar 25 da Torre', 'tower_floor', 25, 2000, NULL, 21)
ON CONFLICT (season_id, id) DO UPDATE SET kind = EXCLUDED.kind, title = EXCLUDED.title, metric = EXCLUDED.metric,
  target = EXCLUDED.target, xp = EXCLUDED.xp, week_parity = EXCLUDED.week_parity, sort_order = EXCLUDED.sort_order;

CREATE OR REPLACE FUNCTION public.season_pass_level(p_xp integer)
 RETURNS integer
 LANGUAGE sql
 IMMUTABLE
 SET search_path TO ''
AS $function$
  -- XP total para cada um dos 20 níveis. Par do SEASON_LEVELS em index.html.
  SELECT COUNT(*)::integer FROM unnest(ARRAY[0, 700, 2050, 3750, 5800, 8100, 10650, 13400, 16400, 19550, 22900, 26450, 30100, 33950, 37950, 42100, 46350, 50800, 55350, 60000]) AS t(xp) WHERE p_xp >= t.xp
$function$
;

CREATE OR REPLACE FUNCTION public.season_mission_period(p_kind text)
 RETURNS text
 LANGUAGE sql
 STABLE
 SET search_path TO ''
AS $function$
  -- Dia, semana (segunda-feira) ou temporada em que a missão vale, no horário de Brasília
  SELECT CASE p_kind
    WHEN 'daily' THEN to_char(NOW() AT TIME ZONE 'America/Sao_Paulo', 'YYYY-MM-DD')
    WHEN 'weekly' THEN to_char(date_trunc('week', NOW() AT TIME ZONE 'America/Sao_Paulo'), 'YYYY-MM-DD')
    ELSE 'season' END
$function$
;

CREATE OR REPLACE FUNCTION public.add_season_xp(p_delta integer)
 RETURNS jsonb
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO ''
AS $function$
DECLARE
  v_uid UUID := auth.uid();
  v_ent public.account_entitlements%ROWTYPE;
BEGIN
  -- Desativada: o XP do passe vem só das missões (complete_season_missions). Mantida para páginas antigas ainda abertas.
  IF v_uid IS NULL THEN RAISE EXCEPTION 'Não autenticado'; END IF;
  INSERT INTO public.account_entitlements (user_id) VALUES (v_uid) ON CONFLICT (user_id) DO NOTHING;
  SELECT * INTO v_ent FROM public.account_entitlements WHERE user_id = v_uid;
  RETURN to_jsonb(v_ent);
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
BEGIN
  IF v_uid IS NULL THEN RAISE EXCEPTION 'Não autenticado'; END IF;
  INSERT INTO public.account_entitlements (user_id) VALUES (v_uid) ON CONFLICT (user_id) DO NOTHING;
  SELECT * INTO v_ent FROM public.account_entitlements WHERE user_id = v_uid FOR UPDATE;

  -- Cada missão vale uma vez por dia, semana ou temporada. As que não valem agora são ignoradas.
  -- Nível e andar da Torre são conferidos no herói salvo na nuvem.
  WITH novas AS (
    INSERT INTO public.season_mission_claims (user_id, season_id, mission_id, period)
    SELECT v_uid, m.season_id, m.id, public.season_mission_period(m.kind)
    FROM public.season_missions m JOIN public.seasons s ON s.id = m.season_id
    WHERE m.season_id = v_ent.season_id AND m.id = ANY(p_ids)
      AND NOW() >= s.starts_at AND NOW() < s.ends_at
      AND (m.week_parity IS NULL OR m.week_parity = MOD(EXTRACT(week FROM NOW() AT TIME ZONE 'America/Sao_Paulo')::integer, 2))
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

CREATE OR REPLACE FUNCTION public.claim_season_reward(p_tier integer, p_track text)
 RETURNS jsonb
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO ''
AS $function$
DECLARE
  v_uid UUID := auth.uid();
  v_ent public.account_entitlements%ROWTYPE;
  v_level INTEGER;
  v_shards INTEGER := 0;
  v_gold INTEGER := 0;
  v_frag INTEGER := 0;
  v_chest BOOLEAN := FALSE;
  v_chest_held BOOLEAN := FALSE;
  v_aura TEXT := NULL;
BEGIN
  IF v_uid IS NULL THEN RAISE EXCEPTION 'Não autenticado'; END IF;
  IF p_tier < 1 OR p_tier > 20 OR p_track NOT IN ('free', 'premium') THEN RAISE EXCEPTION 'Recompensa inválida.'; END IF;
  SELECT * INTO v_ent FROM public.account_entitlements WHERE user_id = v_uid FOR UPDATE;
  v_level := public.season_pass_level(v_ent.season_xp);
  IF v_level < p_tier THEN RAISE EXCEPTION 'Alcance o Nível % do Passe primeiro (atual: %).', p_tier, v_level; END IF;
  IF p_track = 'premium' AND NOT v_ent.season_pass_premium THEN RAISE EXCEPTION 'Ative o Passe de Temporada Premium para resgatar esta recompensa!'; END IF;

  INSERT INTO public.season_pass_claims (user_id, season_id, tier, track) VALUES (v_uid, v_ent.season_id, p_tier, p_track);

  IF p_track = 'free' THEN
    IF p_tier % 5 = 0 THEN v_shards := 25; v_frag := 3;
    ELSE v_gold := 250 * p_tier; v_frag := CASE WHEN p_tier % 2 = 0 THEN 1 ELSE 0 END; END IF;
  ELSE
    IF p_tier = 20 THEN v_shards := 120; v_chest := TRUE; v_aura := 'aura_solar';
    ELSIF p_tier = 10 THEN v_shards := 80; v_chest := TRUE; v_aura := 'aura_astral';
    ELSIF p_tier % 4 = 0 THEN v_shards := 45; v_chest := TRUE;
    ELSE v_shards := 30; v_gold := 450 * p_tier; v_frag := 2; END IF;
  END IF;

  -- Com os baús bloqueados, o baú do nível vai para a conta em vez de ser aberto na hora
  v_chest_held := v_chest AND NOT public.paid_chests_enabled();
  v_chest := v_chest AND NOT v_chest_held;

  UPDATE public.account_entitlements SET
    grimshards = grimshards + v_shards,
    pending_chests = pending_chests + CASE WHEN v_chest_held THEN 1 ELSE 0 END,
    owned_auras = CASE WHEN v_aura IS NOT NULL AND NOT (v_aura = ANY(owned_auras)) THEN array_append(owned_auras, v_aura) ELSE owned_auras END
  WHERE user_id = v_uid RETURNING * INTO v_ent;

  RETURN jsonb_build_object('ok', TRUE, 'shards', v_shards, 'gold', v_gold, 'astral_shards', v_frag, 'grant_chest', v_chest, 'chest_held', v_chest_held, 'aura', v_aura, 'entitlements', to_jsonb(v_ent));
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
  RETURN jsonb_build_object('entitlements', to_jsonb(v_ent), 'season_claims', v_claims, 'server_now', NOW(),
    'season', (SELECT to_jsonb(s) FROM public.seasons s WHERE s.id = v_ent.season_id),
    'missions', (SELECT COALESCE(jsonb_agg(to_jsonb(m) || jsonb_build_object('period', public.season_mission_period(m.kind)) ORDER BY m.sort_order), '[]'::jsonb)
      FROM public.season_missions m WHERE m.season_id = v_ent.season_id
        AND (m.week_parity IS NULL OR m.week_parity = MOD(EXTRACT(week FROM NOW() AT TIME ZONE 'America/Sao_Paulo')::integer, 2))),
    'mission_claims', (SELECT COALESCE(jsonb_agg(jsonb_build_object('id', c.mission_id, 'period', c.period)), '[]'::jsonb)
      FROM public.season_mission_claims c WHERE c.user_id = v_uid AND c.season_id = v_ent.season_id));
END;
$function$
;

REVOKE ALL ON FUNCTION public.season_pass_level(integer) FROM PUBLIC, anon, authenticated;
REVOKE ALL ON FUNCTION public.season_mission_period(text) FROM PUBLIC, anon, authenticated;
REVOKE ALL ON FUNCTION public.complete_season_missions(text[]) FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION public.season_pass_level(integer) TO service_role;
GRANT EXECUTE ON FUNCTION public.season_mission_period(text) TO service_role;
GRANT EXECUTE ON FUNCTION public.complete_season_missions(text[]) TO authenticated, service_role;

COMMIT;
