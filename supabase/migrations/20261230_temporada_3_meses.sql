-- Passe de Temporada para 3 meses: 20 níveis em 60.000 XP, com limite de 1.000 XP por dia.
-- Antes o passe inteiro pedia 9.500 XP e não tinha limite: dava para terminar em menos de uma hora de Auto.
--
-- Como aplicar: Supabase, SQL Editor, colar o arquivo inteiro e executar ANTES de publicar o site.
-- Pode ser executado mais de uma vez. Ninguém perde nível: o XP de cada conta é convertido para o mesmo nível na curva nova.
--
-- Para mudar o fim da temporada: UPDATE public.seasons SET ends_at = '...' WHERE id = 's1_cinzas';

BEGIN;

CREATE TABLE IF NOT EXISTS public.seasons (
  id text NOT NULL,
  name text NOT NULL,
  starts_at timestamp with time zone NOT NULL,
  ends_at timestamp with time zone NOT NULL,
  CONSTRAINT seasons_pkey PRIMARY KEY (id),
  CONSTRAINT seasons_period_check CHECK ((ends_at > starts_at))
);

ALTER TABLE public.seasons ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS seasons_public_read ON public.seasons;
CREATE POLICY seasons_public_read ON public.seasons AS PERMISSIVE FOR SELECT TO anon, authenticated USING (true);
REVOKE ALL ON TABLE public.seasons FROM PUBLIC, anon, authenticated;
GRANT SELECT ON TABLE public.seasons TO anon, authenticated;
GRANT ALL ON TABLE public.seasons TO service_role;

INSERT INTO public.seasons (id, name, starts_at, ends_at)
VALUES ('s1_cinzas', 'Temporada 1: Cinzas Eternas', '2026-12-30 00:00-03', '2027-04-01 00:00-03')
ON CONFLICT (id) DO NOTHING;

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

-- Converte o XP antigo (500 por nível) uma única vez, junto com a criação das colunas do limite diário
DO $$
DECLARE
  v_levels CONSTANT INTEGER[] := ARRAY[0, 700, 2050, 3750, 5800, 8100, 10650, 13400, 16400, 19550, 22900, 26450, 30100, 33950, 37950, 42100, 46350, 50800, 55350, 60000];
BEGIN
  IF NOT EXISTS (SELECT 1 FROM information_schema.columns
                 WHERE table_schema = 'public' AND table_name = 'account_entitlements' AND column_name = 'season_xp_day') THEN
    ALTER TABLE public.account_entitlements
      ADD COLUMN season_xp_today integer DEFAULT 0 NOT NULL,
      ADD COLUMN season_xp_day date;
    UPDATE public.account_entitlements SET season_xp = v_levels[LEAST(20, 1 + season_xp / 500)] WHERE season_xp > 0;
  END IF;
END $$;

CREATE OR REPLACE FUNCTION public.add_season_xp(p_delta integer)
 RETURNS jsonb
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO ''
AS $function$
DECLARE
  c_daily_cap CONSTANT INTEGER := 1000; -- par do SEASON_DAILY_CAP em index.html
  c_max_xp CONSTANT INTEGER := 60000;
  v_uid UUID := auth.uid();
  v_today DATE := (NOW() AT TIME ZONE 'America/Sao_Paulo')::date;
  v_used INTEGER;
  v_gain INTEGER;
  v_ent public.account_entitlements%ROWTYPE;
BEGIN
  IF v_uid IS NULL THEN RAISE EXCEPTION 'Não autenticado'; END IF;
  INSERT INTO public.account_entitlements (user_id) VALUES (v_uid) ON CONFLICT (user_id) DO NOTHING;
  SELECT * INTO v_ent FROM public.account_entitlements WHERE user_id = v_uid FOR UPDATE;
  -- Fora do período da temporada o passe não ganha XP, mas o que já foi conquistado continua resgatável
  IF NOT EXISTS (SELECT 1 FROM public.seasons s WHERE s.id = v_ent.season_id AND NOW() >= s.starts_at AND NOW() < s.ends_at) THEN
    RETURN to_jsonb(v_ent);
  END IF;
  v_used := CASE WHEN v_ent.season_xp_day = v_today THEN v_ent.season_xp_today ELSE 0 END;
  v_gain := GREATEST(LEAST(COALESCE(p_delta, 0), 350, c_daily_cap - v_used, c_max_xp - v_ent.season_xp), 0);
  UPDATE public.account_entitlements SET
    season_xp = season_xp + v_gain,
    season_xp_today = v_used + v_gain,
    season_xp_day = v_today
  WHERE user_id = v_uid RETURNING * INTO v_ent;
  RETURN to_jsonb(v_ent);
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
    'season', (SELECT to_jsonb(s) FROM public.seasons s WHERE s.id = v_ent.season_id));
END;
$function$
;

REVOKE ALL ON FUNCTION public.season_pass_level(integer) FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION public.season_pass_level(integer) TO service_role;

COMMIT;
