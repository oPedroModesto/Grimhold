-- =============================================================================
-- GRIMHOLD: CRÔNICAS DA CINZA (2.5D) — BANCO COMPLETO
-- Contas, saves, ranking, loja, pagamentos, passe de temporada e cupons.
--
-- Fonte: exportação do schema public do projeto Supabase em 30/12/2026, feita com
-- supabase/tools/exportar_esquema.sql. O conteúdo entre BEGIN e COMMIT é a saída
-- da exportação, só com as quebras de linha padronizadas: nada aqui foi deduzido.
-- Já inclui tudo o que há em supabase/migrations, inclusive 20261230_chefe_mundial.sql,
-- 20261230_retorno_dos_jogadores.sql, 20261231_paragon.sql, 20261231_pets.sql e 20270102_ranking_e_missoes_no_servidor.sql, este último com a regra de pontos de 20270102_pontos_por_distancia_de_elo.sql (estes cinco copiados das migrações, no fim do arquivo):
-- em um banco criado por este arquivo, não rode essas migrações de novo.
--
-- PARA QUE SERVE: recriar o banco em um projeto Supabase NOVO e VAZIO (Postgres 17).
-- Cole no SQL Editor e rode uma vez. Em um banco que já tem as tabelas, o script
-- para no primeiro CREATE TABLE e a transação é desfeita: ele não atualiza bancos.
--
-- NÃO INCLUI DADOS: o catálogo (store_products) e os cupons (promo_codes) nascem
-- vazios. Também ficam fora os segredos das Edge Functions (ASAAS_API_KEY,
-- ASAAS_WEBHOOK_TOKEN) e as configurações de Auth.
--
-- AO MUDAR O BANCO: rode a exportação de novo e troque o conteúdo entre BEGIN e COMMIT.
-- =============================================================================

BEGIN;

-- Exportado do schema public (Postgres 17.12)
SET check_function_bodies = off;

-- extensão instalada: pg_stat_statements (schema extensions)

-- extensão instalada: pgcrypto (schema extensions)

-- extensão instalada: plpgsql (schema pg_catalog)

-- extensão instalada: supabase_vault (schema vault)

-- extensão instalada: uuid-ossp (schema extensions)

CREATE TABLE public.account_entitlements (
  user_id uuid NOT NULL,
  grimshards integer DEFAULT 0 NOT NULL,
  is_founder boolean DEFAULT false NOT NULL,
  first_shard_bonus_used boolean DEFAULT false NOT NULL,
  vip_until timestamp with time zone,
  season_id text DEFAULT 's1_cinzas'::text NOT NULL,
  season_pass_premium boolean DEFAULT false NOT NULL,
  season_xp integer DEFAULT 0 NOT NULL,
  owned_auras text[] DEFAULT ARRAY[]::text[] NOT NULL,
  equipped_aura text,
  owned_pets text[] DEFAULT ARRAY[]::text[] NOT NULL,
  equipped_pet text,
  extra_bag_slots integer DEFAULT 0 NOT NULL,
  extra_char_slots integer DEFAULT 0 NOT NULL,
  extra_wardrobe_slots integer DEFAULT 0 NOT NULL,
  boost_xp_until timestamp with time zone,
  boost_luck_until timestamp with time zone,
  forge_protectors integer DEFAULT 0 NOT NULL,
  pending_chests integer DEFAULT 0 NOT NULL,
  created_at timestamp with time zone DEFAULT now() NOT NULL,
  updated_at timestamp with time zone DEFAULT now() NOT NULL
);

CREATE TABLE public.characters (
  id uuid DEFAULT gen_random_uuid() NOT NULL,
  user_id uuid NOT NULL,
  slot_id text NOT NULL,
  name text NOT NULL,
  class_id text NOT NULL,
  level integer DEFAULT 1 NOT NULL,
  elo integer DEFAULT 150 NOT NULL,
  power integer DEFAULT 100 NOT NULL,
  max_tower_floor integer DEFAULT 0 NOT NULL,
  rebirths integer DEFAULT 0 NOT NULL,
  difficulty text DEFAULT 'normal'::text NOT NULL,
  weapon_rarity text DEFAULT 'common'::text NOT NULL,
  armor_rarity text DEFAULT 'common'::text NOT NULL,
  save_version integer DEFAULT 4 NOT NULL,
  save_data jsonb NOT NULL,
  created_at timestamp with time zone DEFAULT now() NOT NULL,
  updated_at timestamp with time zone DEFAULT now() NOT NULL
);

CREATE TABLE public.payment_orders (
  id uuid DEFAULT gen_random_uuid() NOT NULL,
  user_id uuid NOT NULL,
  product_id text NOT NULL,
  asaas_payment_id text,
  billing_type text DEFAULT 'PIX'::text NOT NULL,
  amount_brl numeric(10,2) NOT NULL,
  status text DEFAULT 'PENDING'::text NOT NULL,
  invoice_url text,
  pix_payload text,
  pix_qr_base64 text,
  paid_at timestamp with time zone,
  created_at timestamp with time zone DEFAULT now() NOT NULL,
  updated_at timestamp with time zone DEFAULT now() NOT NULL,
  credited_shards integer,
  benefits_revoked_at timestamp with time zone
);

CREATE TABLE public.profiles (
  id uuid NOT NULL,
  display_name text DEFAULT 'Aventureiro'::text NOT NULL,
  active_slot_id text,
  created_at timestamp with time zone DEFAULT now() NOT NULL,
  updated_at timestamp with time zone DEFAULT now() NOT NULL,
  asaas_customer_id text
);

CREATE TABLE public.promo_codes (
  code text NOT NULL,
  description text NOT NULL,
  reward_shards integer DEFAULT 0 NOT NULL,
  reward_gold integer DEFAULT 0 NOT NULL,
  reward_chests integer DEFAULT 0 NOT NULL,
  reward_vip_days integer DEFAULT 0 NOT NULL,
  max_uses integer DEFAULT 1000 NOT NULL,
  used_count integer DEFAULT 0 NOT NULL,
  expires_at timestamp with time zone,
  active boolean DEFAULT true NOT NULL,
  created_at timestamp with time zone DEFAULT now() NOT NULL
);

CREATE TABLE public.promo_redemptions (
  user_id uuid NOT NULL,
  code text NOT NULL,
  redeemed_at timestamp with time zone DEFAULT now() NOT NULL
);

CREATE TABLE public.season_mission_claims (
  user_id uuid NOT NULL,
  season_id text NOT NULL,
  mission_id text NOT NULL,
  period text NOT NULL,
  claimed_at timestamp with time zone DEFAULT now() NOT NULL
);

CREATE TABLE public.season_missions (
  id text NOT NULL,
  season_id text NOT NULL,
  kind text NOT NULL,
  title text NOT NULL,
  metric text NOT NULL,
  target integer NOT NULL,
  xp integer NOT NULL,
  week_parity integer,
  sort_order integer DEFAULT 0 NOT NULL
);

CREATE TABLE public.season_pass_claims (
  user_id uuid NOT NULL,
  season_id text DEFAULT 's1_cinzas'::text NOT NULL,
  tier integer NOT NULL,
  track text NOT NULL,
  claimed_at timestamp with time zone DEFAULT now() NOT NULL
);

CREATE TABLE public.seasons (
  id text NOT NULL,
  name text NOT NULL,
  starts_at timestamp with time zone NOT NULL,
  ends_at timestamp with time zone NOT NULL
);

CREATE TABLE public.store_products (
  id text NOT NULL,
  title text NOT NULL,
  description text NOT NULL,
  category text NOT NULL,
  price_brl numeric(10,2) NOT NULL,
  shards_amount integer DEFAULT 0 NOT NULL,
  vip_days integer DEFAULT 0 NOT NULL,
  grants_founder boolean DEFAULT false NOT NULL,
  grants_season_pass boolean DEFAULT false NOT NULL,
  grants_chests integer DEFAULT 0 NOT NULL,
  badge text,
  sort_order integer DEFAULT 0 NOT NULL,
  active boolean DEFAULT true NOT NULL
);

ALTER TABLE public.account_entitlements ADD CONSTRAINT account_entitlements_extra_bag_slots_check CHECK (((extra_bag_slots >= 0) AND (extra_bag_slots <= 100)));

ALTER TABLE public.account_entitlements ADD CONSTRAINT account_entitlements_extra_wardrobe_slots_check CHECK (((extra_wardrobe_slots >= 0) AND (extra_wardrobe_slots <= 3)));

ALTER TABLE public.account_entitlements ADD CONSTRAINT account_entitlements_extra_char_slots_check CHECK (((extra_char_slots >= 0) AND (extra_char_slots <= 6)));

ALTER TABLE public.account_entitlements ADD CONSTRAINT account_entitlements_forge_protectors_check CHECK ((forge_protectors >= 0));

ALTER TABLE public.account_entitlements ADD CONSTRAINT account_entitlements_pending_chests_check CHECK ((pending_chests >= 0));

ALTER TABLE public.account_entitlements ADD CONSTRAINT account_entitlements_pkey PRIMARY KEY (user_id);

ALTER TABLE public.account_entitlements ADD CONSTRAINT account_entitlements_season_xp_check CHECK ((season_xp >= 0));

ALTER TABLE public.characters ADD CONSTRAINT characters_class_id_check CHECK ((class_id = ANY (ARRAY['warrior'::text, 'mage'::text, 'rogue'::text])));

ALTER TABLE public.characters ADD CONSTRAINT characters_difficulty_check CHECK ((difficulty = ANY (ARRAY['normal'::text, 'nightmare'::text, 'inferno'::text])));

ALTER TABLE public.characters ADD CONSTRAINT characters_level_check CHECK (((level >= 1) AND (level <= 200)));

ALTER TABLE public.characters ADD CONSTRAINT characters_name_check CHECK (((char_length(name) >= 1) AND (char_length(name) <= 24)));

ALTER TABLE public.characters ADD CONSTRAINT characters_pkey PRIMARY KEY (id);

ALTER TABLE public.characters ADD CONSTRAINT characters_user_slot_unique UNIQUE (user_id, slot_id);

ALTER TABLE public.payment_orders ADD CONSTRAINT payment_orders_asaas_payment_id_key UNIQUE (asaas_payment_id);

ALTER TABLE public.payment_orders ADD CONSTRAINT payment_orders_pkey PRIMARY KEY (id);

ALTER TABLE public.payment_orders ADD CONSTRAINT payment_orders_status_check CHECK ((status = ANY (ARRAY['PENDING'::text, 'PAID'::text, 'FAILED'::text, 'CANCELLED'::text, 'REFUNDED'::text])));

ALTER TABLE public.profiles ADD CONSTRAINT profiles_pkey PRIMARY KEY (id);

ALTER TABLE public.promo_codes ADD CONSTRAINT promo_codes_pkey PRIMARY KEY (code);

ALTER TABLE public.promo_redemptions ADD CONSTRAINT promo_redemptions_pkey PRIMARY KEY (user_id, code);

ALTER TABLE public.season_pass_claims ADD CONSTRAINT season_pass_claims_pkey PRIMARY KEY (user_id, season_id, tier, track);

ALTER TABLE public.season_pass_claims ADD CONSTRAINT season_pass_claims_tier_check CHECK (((tier >= 1) AND (tier <= 20)));

ALTER TABLE public.season_pass_claims ADD CONSTRAINT season_pass_claims_track_check CHECK ((track = ANY (ARRAY['free'::text, 'premium'::text])));

ALTER TABLE public.store_products ADD CONSTRAINT store_products_category_check CHECK ((category = ANY (ARRAY['bundle'::text, 'vip'::text, 'pass'::text, 'shards'::text])));

ALTER TABLE public.store_products ADD CONSTRAINT store_products_pkey PRIMARY KEY (id);

ALTER TABLE public.store_products ADD CONSTRAINT store_products_price_brl_check CHECK ((price_brl >= 5.00));

ALTER TABLE public.account_entitlements ADD CONSTRAINT account_entitlements_user_id_fkey FOREIGN KEY (user_id) REFERENCES auth.users(id) ON DELETE CASCADE;

ALTER TABLE public.characters ADD CONSTRAINT characters_user_id_fkey FOREIGN KEY (user_id) REFERENCES auth.users(id) ON DELETE CASCADE;

ALTER TABLE public.payment_orders ADD CONSTRAINT payment_orders_product_id_fkey FOREIGN KEY (product_id) REFERENCES store_products(id);

ALTER TABLE public.payment_orders ADD CONSTRAINT payment_orders_user_id_fkey FOREIGN KEY (user_id) REFERENCES auth.users(id) ON DELETE CASCADE;

ALTER TABLE public.profiles ADD CONSTRAINT profiles_id_fkey FOREIGN KEY (id) REFERENCES auth.users(id) ON DELETE CASCADE;

ALTER TABLE public.promo_redemptions ADD CONSTRAINT promo_redemptions_code_fkey FOREIGN KEY (code) REFERENCES promo_codes(code) ON DELETE CASCADE;

ALTER TABLE public.promo_redemptions ADD CONSTRAINT promo_redemptions_user_id_fkey FOREIGN KEY (user_id) REFERENCES auth.users(id) ON DELETE CASCADE;

ALTER TABLE public.season_pass_claims ADD CONSTRAINT season_pass_claims_user_id_fkey FOREIGN KEY (user_id) REFERENCES auth.users(id) ON DELETE CASCADE;

ALTER TABLE public.seasons ADD CONSTRAINT seasons_pkey PRIMARY KEY (id);

ALTER TABLE public.seasons ADD CONSTRAINT seasons_period_check CHECK ((ends_at > starts_at));

ALTER TABLE public.season_missions ADD CONSTRAINT season_missions_pkey PRIMARY KEY (season_id, id);

ALTER TABLE public.season_missions ADD CONSTRAINT season_missions_kind_check CHECK ((kind = ANY (ARRAY['daily'::text, 'weekly'::text, 'season'::text])));

ALTER TABLE public.season_missions ADD CONSTRAINT season_missions_season_id_fkey FOREIGN KEY (season_id) REFERENCES public.seasons(id) ON DELETE CASCADE;

ALTER TABLE public.season_mission_claims ADD CONSTRAINT season_mission_claims_pkey PRIMARY KEY (user_id, season_id, mission_id, period);

ALTER TABLE public.season_mission_claims ADD CONSTRAINT season_mission_claims_user_id_fkey FOREIGN KEY (user_id) REFERENCES auth.users(id) ON DELETE CASCADE;

CREATE INDEX idx_characters_elo_desc ON public.characters USING btree (elo DESC, power DESC);

CREATE INDEX idx_characters_power_desc ON public.characters USING btree (power DESC);

CREATE INDEX idx_characters_tower_desc ON public.characters USING btree (max_tower_floor DESC);

CREATE INDEX idx_characters_user_id ON public.characters USING btree (user_id);

CREATE INDEX idx_payment_orders_user ON public.payment_orders USING btree (user_id, created_at DESC);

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

CREATE OR REPLACE FUNCTION public.consume_entitlement_item(p_kind text)
 RETURNS jsonb
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO ''
AS $function$
DECLARE
  v_uid UUID := auth.uid();
  v_ent public.account_entitlements%ROWTYPE;
BEGIN
  IF v_uid IS NULL THEN RAISE EXCEPTION 'Não autenticado'; END IF;
  SELECT * INTO v_ent FROM public.account_entitlements WHERE user_id = v_uid FOR UPDATE;
  IF p_kind = 'forge_protector' THEN
    IF v_ent.forge_protectors <= 0 THEN RAISE EXCEPTION 'Sem Martelo Protetor disponível.'; END IF;
    UPDATE public.account_entitlements SET forge_protectors = forge_protectors - 1 WHERE user_id = v_uid RETURNING * INTO v_ent;
  ELSIF p_kind = 'pending_chest' THEN
    IF NOT public.paid_chests_enabled() THEN RAISE EXCEPTION 'Os baús estão bloqueados no momento. O seu continua guardado.'; END IF;
    IF v_ent.pending_chests <= 0 THEN RAISE EXCEPTION 'Sem Baú Mítico pendente.'; END IF;
    UPDATE public.account_entitlements SET pending_chests = pending_chests - 1 WHERE user_id = v_uid RETURNING * INTO v_ent;
  ELSE RAISE EXCEPTION 'Tipo inválido.'; END IF;
  RETURN to_jsonb(v_ent);
END;
$function$
;

CREATE OR REPLACE FUNCTION public.equip_aura(p_aura_id text)
 RETURNS jsonb
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO ''
AS $function$
DECLARE
  v_uid UUID := auth.uid();
  v_ent public.account_entitlements%ROWTYPE;
BEGIN
  IF v_uid IS NULL THEN RAISE EXCEPTION 'Não autenticado'; END IF;
  SELECT * INTO v_ent FROM public.account_entitlements WHERE user_id = v_uid FOR UPDATE;
  IF p_aura_id IS NOT NULL AND NOT (p_aura_id = ANY(v_ent.owned_auras)) THEN RAISE EXCEPTION 'Aura não desbloqueada.'; END IF;
  UPDATE public.account_entitlements SET equipped_aura = p_aura_id WHERE user_id = v_uid RETURNING * INTO v_ent;
  RETURN to_jsonb(v_ent);
END;
$function$
;

CREATE OR REPLACE FUNCTION public.fulfill_asaas_payment(p_asaas_payment_id text)
 RETURNS jsonb
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO ''
AS $function$
DECLARE
  v_ord public.payment_orders%ROWTYPE;
  v_prod public.store_products%ROWTYPE;
  v_ent public.account_entitlements%ROWTYPE;
  v_shards_credit INTEGER;
BEGIN
  SELECT * INTO v_ord FROM public.payment_orders WHERE asaas_payment_id = p_asaas_payment_id FOR UPDATE;
  IF NOT FOUND THEN RETURN jsonb_build_object('ok', FALSE, 'reason', 'order_not_found'); END IF;
  IF v_ord.status = 'PAID' THEN RETURN jsonb_build_object('ok', TRUE, 'already_paid', TRUE); END IF;
  IF v_ord.status = 'REFUNDED' THEN RETURN jsonb_build_object('ok', FALSE, 'reason', 'order_refunded'); END IF;

  SELECT * INTO v_prod FROM public.store_products WHERE id = v_ord.product_id;
  INSERT INTO public.account_entitlements (user_id) VALUES (v_ord.user_id) ON CONFLICT (user_id) DO NOTHING;
  SELECT * INTO v_ent FROM public.account_entitlements WHERE user_id = v_ord.user_id FOR UPDATE;

  v_shards_credit := v_prod.shards_amount;
  IF v_prod.category = 'shards' AND NOT v_ent.first_shard_bonus_used THEN v_shards_credit := v_prod.shards_amount * 2; END IF;

  UPDATE public.account_entitlements SET
    grimshards = grimshards + v_shards_credit,
    first_shard_bonus_used = CASE WHEN v_prod.category = 'shards' THEN TRUE ELSE first_shard_bonus_used END,
    is_founder = is_founder OR v_prod.grants_founder,
    owned_auras = CASE WHEN v_prod.grants_founder AND NOT ('aura_founder' = ANY(owned_auras)) THEN array_append(owned_auras, 'aura_founder') ELSE owned_auras END,
    equipped_aura = CASE WHEN v_prod.grants_founder AND equipped_aura IS NULL THEN 'aura_founder' ELSE equipped_aura END,
    extra_bag_slots = CASE WHEN v_prod.grants_founder AND NOT v_ent.is_founder THEN LEAST(extra_bag_slots + 10, 100) ELSE extra_bag_slots END,
    vip_until = CASE WHEN v_prod.vip_days > 0 THEN GREATEST(COALESCE(vip_until, NOW()), NOW()) + (v_prod.vip_days || ' days')::INTERVAL ELSE vip_until END,
    season_pass_premium = season_pass_premium OR v_prod.grants_season_pass,
    pending_chests = pending_chests + v_prod.grants_chests
  WHERE user_id = v_ord.user_id;

  UPDATE public.payment_orders SET status = 'PAID', paid_at = NOW(), credited_shards = v_shards_credit WHERE id = v_ord.id;
  RETURN jsonb_build_object('ok', TRUE, 'credited_shards', v_shards_credit, 'product_id', v_prod.id);
END;
$function$
;

CREATE OR REPLACE FUNCTION public.get_global_leaderboard(p_limit integer DEFAULT 50)
 RETURNS TABLE(id text, user_id uuid, slot_id text, name text, guild text, class_id text, lv integer, elo integer, power integer, tower integer, rebirths integer, rar text, arm_rar text)
 LANGUAGE sql
 SECURITY DEFINER
 SET search_path TO ''
AS $function$
  SELECT
    'cloud_' || c.id::TEXT AS id,
    c.user_id,
    c.slot_id,
    c.name,
    COALESCE(NULLIF(p.display_name, ''), 'Nuvem') AS guild,
    c.class_id,
    c.level AS lv,
    c.elo,
    c.power,
    c.max_tower_floor AS tower,
    c.rebirths,
    c.weapon_rarity AS rar,
    c.armor_rarity AS arm_rar
  FROM public.characters c
  LEFT JOIN public.profiles p ON p.id = c.user_id
  ORDER BY c.elo DESC, c.power DESC
  LIMIT LEAST(GREATEST(p_limit, 1), 100);
$function$
;

CREATE OR REPLACE FUNCTION public.get_global_leaderboard_v2(p_limit integer DEFAULT 50)
 RETURNS TABLE(id text, user_id uuid, slot_id text, name text, guild text, class_id text, lv integer, elo integer, power integer, tower integer, rebirths integer, rar text, arm_rar text, is_founder boolean, is_vip boolean, equipped_aura text, look text)
 LANGUAGE sql
 SECURITY DEFINER
 SET search_path TO ''
AS $function$
  SELECT
    'cloud_' || c.id::TEXT AS id, c.user_id, c.slot_id, c.name,
    COALESCE(NULLIF(p.display_name, ''), 'Nuvem') AS guild,
    c.class_id, c.level AS lv, c.elo, c.power, c.max_tower_floor AS tower, c.rebirths,
    c.weapon_rarity AS rar, c.armor_rarity AS arm_rar,
    COALESCE(e.is_founder, FALSE) AS is_founder,
    COALESCE(e.vip_until > NOW(), FALSE) AS is_vip,
    e.equipped_aura,
    CASE WHEN c.save_data->>'look' = 'f' THEN 'f' ELSE 'm' END AS look
  FROM public.characters c
  LEFT JOIN public.profiles p ON p.id = c.user_id
  LEFT JOIN public.account_entitlements e ON e.user_id = c.user_id
  ORDER BY c.elo DESC, c.power DESC
  LIMIT LEAST(GREATEST(p_limit, 1), 100);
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

CREATE OR REPLACE FUNCTION public.handle_new_user()
 RETURNS trigger
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO ''
AS $function$
BEGIN
  INSERT INTO public.profiles (id, display_name)
  VALUES (NEW.id, COALESCE(NULLIF(TRIM(NEW.raw_user_meta_data ->> 'display_name'), ''), SPLIT_PART(NEW.email, '@', 1), 'Aventureiro'))
  ON CONFLICT (id) DO NOTHING;
  INSERT INTO public.account_entitlements (user_id) VALUES (NEW.id) ON CONFLICT (user_id) DO NOTHING;
  RETURN NEW;
END;
$function$
;

CREATE OR REPLACE FUNCTION public.paid_chests_enabled()
 RETURNS boolean
 LANGUAGE sql
 STABLE
 SET search_path TO ''
AS $function$ SELECT FALSE $function$
;

CREATE OR REPLACE FUNCTION public.redeem_promo_code(p_code text)
 RETURNS jsonb
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO ''
AS $function$
DECLARE
  v_uid UUID := auth.uid();
  v_norm TEXT := UPPER(TRIM(COALESCE(p_code, '')));
  v_promo public.promo_codes%ROWTYPE;
  v_ent public.account_entitlements%ROWTYPE;
BEGIN
  IF v_uid IS NULL THEN RAISE EXCEPTION 'Não autenticado'; END IF;
  IF v_norm = '' THEN RAISE EXCEPTION 'Digite um código promocional.'; END IF;
  SELECT * INTO v_promo FROM public.promo_codes WHERE code = v_norm FOR UPDATE;
  IF NOT FOUND OR NOT v_promo.active THEN RAISE EXCEPTION 'Código promocional inválido ou desativado.'; END IF;
  IF v_promo.expires_at IS NOT NULL AND v_promo.expires_at < NOW() THEN RAISE EXCEPTION 'Este cupom já expirou.'; END IF;
  IF v_promo.used_count >= v_promo.max_uses THEN RAISE EXCEPTION 'Este cupom atingiu o limite máximo de resgates.'; END IF;
  IF EXISTS (SELECT 1 FROM public.promo_redemptions WHERE user_id = v_uid AND code = v_norm) THEN RAISE EXCEPTION 'Você já resgatou este cupom nesta conta!'; END IF;

  INSERT INTO public.promo_redemptions (user_id, code) VALUES (v_uid, v_norm);
  UPDATE public.promo_codes SET used_count = used_count + 1 WHERE code = v_norm;
  INSERT INTO public.account_entitlements (user_id) VALUES (v_uid) ON CONFLICT (user_id) DO NOTHING;

  UPDATE public.account_entitlements SET
    grimshards = grimshards + v_promo.reward_shards,
    pending_chests = pending_chests + v_promo.reward_chests,
    vip_until = CASE WHEN v_promo.reward_vip_days > 0 THEN GREATEST(COALESCE(vip_until, NOW()), NOW()) + (v_promo.reward_vip_days || ' days')::INTERVAL ELSE vip_until END
  WHERE user_id = v_uid RETURNING * INTO v_ent;

  RETURN jsonb_build_object('ok', TRUE, 'description', v_promo.description, 'shards', v_promo.reward_shards, 'gold', v_promo.reward_gold, 'chests', v_promo.reward_chests, 'vip_days', v_promo.reward_vip_days, 'entitlements', to_jsonb(v_ent));
END;
$function$
;

CREATE OR REPLACE FUNCTION public.refund_asaas_payment(p_asaas_payment_id text)
 RETURNS jsonb
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO ''
AS $function$
DECLARE
  v_ord public.payment_orders%ROWTYPE;
  v_prod public.store_products%ROWTYPE;
  v_ent public.account_entitlements%ROWTYPE;
  v_shards INTEGER;
  v_first BOOLEAN;
  v_bonus BOOLEAN;
  v_lose_founder BOOLEAN;
  v_lose_pass BOOLEAN;
  v_pass_shards INTEGER := 0;
  v_pass_chests INTEGER := 0;
  v_vip_with TIMESTAMPTZ;
  v_vip_without TIMESTAMPTZ;
  v_vip_cut INTERVAL := INTERVAL '0';
  v_grant RECORD;
BEGIN
  SELECT * INTO v_ord FROM public.payment_orders WHERE asaas_payment_id = p_asaas_payment_id FOR UPDATE;
  IF NOT FOUND THEN RETURN jsonb_build_object('ok', FALSE, 'reason', 'order_not_found'); END IF;
  IF v_ord.benefits_revoked_at IS NOT NULL THEN RETURN jsonb_build_object('ok', TRUE, 'already_refunded', TRUE); END IF;

  -- Pedido que nunca foi creditado: só muda o status, não há o que retirar
  IF v_ord.paid_at IS NULL THEN
    UPDATE public.payment_orders SET status = 'REFUNDED' WHERE id = v_ord.id;
    RETURN jsonb_build_object('ok', TRUE, 'revoked', FALSE);
  END IF;

  SELECT * INTO v_prod FROM public.store_products WHERE id = v_ord.product_id;
  SELECT * INTO v_ent FROM public.account_entitlements WHERE user_id = v_ord.user_id FOR UPDATE;

  -- Pedidos antigos não têm credited_shards: o bônus de 2x foi do primeiro pacote pago
  v_first := v_prod.category = 'shards' AND NOT EXISTS (
    SELECT 1 FROM public.payment_orders o JOIN public.store_products p ON p.id = o.product_id
    WHERE o.user_id = v_ord.user_id AND p.category = 'shards' AND o.paid_at < v_ord.paid_at);
  v_shards := COALESCE(v_ord.credited_shards, v_prod.shards_amount * CASE WHEN v_first THEN 2 ELSE 1 END);
  v_bonus := v_prod.category = 'shards' AND v_shards > v_prod.shards_amount;

  -- VIP: refaz a linha do tempo com e sem este pedido e retira só a diferença. Assim, os dias
  -- que o pedido reembolsado já usou não são descontados de outra compra ou de um cupom.
  IF v_prod.vip_days > 0 THEN
    FOR v_grant IN
      SELECT o.paid_at AS at, p.vip_days AS days, o.id = v_ord.id AS refunded
        FROM public.payment_orders o JOIN public.store_products p ON p.id = o.product_id
        WHERE o.user_id = v_ord.user_id AND p.vip_days > 0 AND o.paid_at IS NOT NULL AND (o.status = 'PAID' OR o.id = v_ord.id)
      UNION ALL
      SELECT r.redeemed_at, c.reward_vip_days, FALSE
        FROM public.promo_redemptions r JOIN public.promo_codes c ON c.code = r.code
        WHERE r.user_id = v_ord.user_id AND c.reward_vip_days > 0
      ORDER BY 1
    LOOP
      v_vip_with := GREATEST(COALESCE(v_vip_with, v_grant.at), v_grant.at) + make_interval(days => v_grant.days);
      IF NOT v_grant.refunded THEN
        v_vip_without := GREATEST(COALESCE(v_vip_without, v_grant.at), v_grant.at) + make_interval(days => v_grant.days);
      END IF;
    END LOOP;
    v_vip_cut := COALESCE(v_vip_with - v_vip_without, make_interval(days => v_prod.vip_days));
  END IF;

  -- Fundador e Passe só saem se nenhum outro pedido pago também os garantir
  v_lose_founder := v_prod.grants_founder AND NOT EXISTS (
    SELECT 1 FROM public.payment_orders o JOIN public.store_products p ON p.id = o.product_id
    WHERE o.user_id = v_ord.user_id AND o.id <> v_ord.id AND o.status = 'PAID' AND p.grants_founder);
  v_lose_pass := v_prod.grants_season_pass AND NOT EXISTS (
    SELECT 1 FROM public.payment_orders o JOIN public.store_products p ON p.id = o.product_id
    WHERE o.user_id = v_ord.user_id AND o.id <> v_ord.id AND o.status = 'PAID' AND p.grants_season_pass);

  -- Recompensas premium resgatadas com o passe reembolsado: mesmos valores de claim_season_reward.
  -- Apagar os resgates permite resgatar de novo se a pessoa recomprar o passe.
  IF v_lose_pass THEN
    WITH d AS (
      DELETE FROM public.season_pass_claims
      WHERE user_id = v_ord.user_id AND season_id = v_ent.season_id AND track = 'premium' AND claimed_at >= v_ord.paid_at
      RETURNING tier
    )
    SELECT COALESCE(SUM(CASE WHEN tier = 20 THEN 120 WHEN tier = 10 THEN 80 WHEN tier % 4 = 0 THEN 45 ELSE 30 END), 0),
           COUNT(*) FILTER (WHERE tier = 10 OR tier % 4 = 0)
      INTO v_pass_shards, v_pass_chests FROM d;
  END IF;

  UPDATE public.account_entitlements SET
    grimshards = grimshards - v_shards - v_pass_shards,
    first_shard_bonus_used = CASE WHEN v_bonus THEN FALSE ELSE first_shard_bonus_used END,
    is_founder = CASE WHEN v_lose_founder THEN FALSE ELSE is_founder END,
    owned_auras = CASE WHEN v_lose_founder THEN array_remove(owned_auras, 'aura_founder') ELSE owned_auras END,
    equipped_aura = CASE WHEN v_lose_founder AND equipped_aura = 'aura_founder' THEN NULL ELSE equipped_aura END,
    extra_bag_slots = CASE WHEN v_lose_founder AND v_ent.is_founder THEN GREATEST(extra_bag_slots - 10, 0) ELSE extra_bag_slots END,
    vip_until = vip_until - v_vip_cut,
    season_pass_premium = CASE WHEN v_lose_pass THEN FALSE ELSE season_pass_premium END,
    pending_chests = GREATEST(pending_chests - v_prod.grants_chests - v_pass_chests, 0)
  WHERE user_id = v_ord.user_id RETURNING * INTO v_ent;

  UPDATE public.payment_orders SET status = 'REFUNDED', benefits_revoked_at = NOW() WHERE id = v_ord.id;
  RETURN jsonb_build_object('ok', TRUE, 'revoked', TRUE, 'revoked_shards', v_shards + v_pass_shards, 'balance', v_ent.grimshards);
END;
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

CREATE OR REPLACE FUNCTION public.set_updated_at()
 RETURNS trigger
 LANGUAGE plpgsql
 SET search_path TO ''
AS $function$
BEGIN
  NEW.updated_at = NOW();
  RETURN NEW;
END;
$function$
;

CREATE OR REPLACE FUNCTION public.spend_grimshards(p_item_id text)
 RETURNS jsonb
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO ''
AS $function$
DECLARE
  v_uid UUID := auth.uid();
  v_ent public.account_entitlements%ROWTYPE;
  v_cost INTEGER;
  v_grant_chest BOOLEAN := FALSE;
  v_wardrobe INTEGER := 0;
  v_pet TEXT := CASE WHEN p_item_id LIKE 'pet\_%' THEN substr(p_item_id, 5) END;
BEGIN
  IF v_uid IS NULL THEN RAISE EXCEPTION 'Não autenticado'; END IF;
  INSERT INTO public.account_entitlements (user_id) VALUES (v_uid) ON CONFLICT (user_id) DO NOTHING;
  SELECT * INTO v_ent FROM public.account_entitlements WHERE user_id = v_uid FOR UPDATE;

  IF p_item_id = 'aura_crimson' THEN v_cost := 200; IF 'aura_crimson' = ANY(v_ent.owned_auras) THEN RAISE EXCEPTION 'Você já possui esta aura!'; END IF;
  ELSIF p_item_id = 'aura_astral' THEN v_cost := 300; IF 'aura_astral' = ANY(v_ent.owned_auras) THEN RAISE EXCEPTION 'Você já possui esta aura!'; END IF;
  ELSIF p_item_id = 'aura_solar' THEN v_cost := 450; IF 'aura_solar' = ANY(v_ent.owned_auras) THEN RAISE EXCEPTION 'Você já possui esta aura!'; END IF;
  ELSIF p_item_id = 'boost_xp_2h' THEN v_cost := 60;
  ELSIF p_item_id = 'boost_luck_2h' THEN v_cost := 80;
  ELSIF p_item_id = 'qol_bag_20' THEN v_cost := 120; IF v_ent.extra_bag_slots >= 60 THEN RAISE EXCEPTION 'Limite máximo de expansão de mochila atingido!'; END IF;
  ELSIF p_item_id = 'qol_char_slot' THEN v_cost := 180; IF v_ent.extra_char_slots >= 4 THEN RAISE EXCEPTION 'Limite máximo de slots extras de herói atingido!'; END IF;
  ELSIF p_item_id IN ('qol_wardrobe_1', 'qol_wardrobe_2', 'qol_wardrobe_3', 'qol_wardrobe_pack') THEN
    -- Cada espaço tem o seu preço e só abre na ordem, então uma tela desatualizada nunca cobra um valor diferente do que mostrou
    IF v_ent.extra_wardrobe_slots >= 3 THEN RAISE EXCEPTION 'Você já abriu todos os espaços do Armário!'; END IF;
    IF p_item_id = 'qol_wardrobe_pack' THEN
      IF v_ent.extra_wardrobe_slots > 0 THEN RAISE EXCEPTION 'O pacote é só para quem ainda não abriu nenhum espaço extra. Nenhum Cristal foi gasto.'; END IF;
      v_cost := 800; v_wardrobe := 3;
    ELSE
      IF right(p_item_id, 1)::integer <> v_ent.extra_wardrobe_slots + 1 THEN RAISE EXCEPTION 'O próximo espaço do Armário mudou. Recarregue a página. Nenhum Cristal foi gasto.'; END IF;
      v_cost := (ARRAY[200, 300, 500])[v_ent.extra_wardrobe_slots + 1]; v_wardrobe := 1;
    END IF;
  ELSIF p_item_id = 'item_mythic_chest' THEN
    IF NOT public.paid_chests_enabled() THEN RAISE EXCEPTION 'Baú indisponível no momento. Nenhum Cristal foi gasto.'; END IF;
    v_cost := 150; v_grant_chest := TRUE;
  ELSIF p_item_id = 'item_forge_shield' THEN v_cost := 90;
  ELSIF v_pet IS NOT NULL THEN
    v_cost := public.pet_cost(v_pet);
    IF v_cost IS NULL THEN RAISE EXCEPTION 'Este pet não está à venda. Nenhum Cristal foi gasto.'; END IF;
    IF v_pet = ANY(v_ent.owned_pets) THEN RAISE EXCEPTION 'Você já tem este pet! Nenhum Cristal foi gasto.'; END IF;
  ELSE RAISE EXCEPTION 'Item inválido na Loja de Cristais.'; END IF;

  IF v_ent.grimshards < v_cost THEN RAISE EXCEPTION 'Cristais insuficientes (necessário: % 💠).', v_cost; END IF;

  UPDATE public.account_entitlements SET
    grimshards = grimshards - v_cost,
    owned_auras = CASE WHEN p_item_id IN ('aura_crimson', 'aura_astral', 'aura_solar') THEN array_append(owned_auras, p_item_id) ELSE owned_auras END,
    equipped_aura = CASE WHEN p_item_id IN ('aura_crimson', 'aura_astral', 'aura_solar') THEN p_item_id ELSE equipped_aura END,
    owned_pets = CASE WHEN v_pet IS NOT NULL THEN array_append(owned_pets, v_pet) ELSE owned_pets END,
    equipped_pet = COALESCE(v_pet, equipped_pet),
    boost_xp_until = CASE WHEN p_item_id = 'boost_xp_2h' THEN GREATEST(COALESCE(boost_xp_until, NOW()), NOW()) + INTERVAL '2 hours' ELSE boost_xp_until END,
    boost_luck_until = CASE WHEN p_item_id = 'boost_luck_2h' THEN GREATEST(COALESCE(boost_luck_until, NOW()), NOW()) + INTERVAL '2 hours' ELSE boost_luck_until END,
    extra_bag_slots = CASE WHEN p_item_id = 'qol_bag_20' THEN extra_bag_slots + 20 ELSE extra_bag_slots END,
    extra_char_slots = CASE WHEN p_item_id = 'qol_char_slot' THEN extra_char_slots + 1 ELSE extra_char_slots END,
    extra_wardrobe_slots = extra_wardrobe_slots + v_wardrobe,
    forge_protectors = CASE WHEN p_item_id = 'item_forge_shield' THEN forge_protectors + 1 ELSE forge_protectors END
  WHERE user_id = v_uid RETURNING * INTO v_ent;

  RETURN jsonb_build_object('ok', TRUE, 'grant_chest', v_grant_chest, 'entitlements', to_jsonb(v_ent));
END;
$function$
;

CREATE OR REPLACE FUNCTION public.validate_character_save()
 RETURNS trigger
 LANGUAGE plpgsql
 SET search_path TO ''
AS $function$
DECLARE
  v_max_power INTEGER;
BEGIN
  NEW.level := LEAST(GREATEST(NEW.level, 1), 100);
  NEW.rebirths := LEAST(GREATEST(NEW.rebirths, 0), 50);
  NEW.max_tower_floor := LEAST(GREATEST(NEW.max_tower_floor, 0), 500);
  NEW.elo := LEAST(GREATEST(NEW.elo, 0), 15000);
  v_max_power := (NEW.level * 1200 + 8000) * (1 + NEW.rebirths * 2);
  NEW.power := LEAST(GREATEST(NEW.power, 50), v_max_power);
  RETURN NEW;
END;
$function$
;

CREATE TRIGGER trg_entitlements_updated_at BEFORE UPDATE ON public.account_entitlements FOR EACH ROW EXECUTE FUNCTION set_updated_at();

CREATE TRIGGER on_auth_user_created AFTER INSERT ON auth.users FOR EACH ROW EXECUTE FUNCTION handle_new_user();

CREATE TRIGGER trg_characters_anticheat BEFORE INSERT OR UPDATE ON public.characters FOR EACH ROW EXECUTE FUNCTION validate_character_save();

CREATE TRIGGER trg_characters_updated_at BEFORE UPDATE ON public.characters FOR EACH ROW EXECUTE FUNCTION set_updated_at();

CREATE TRIGGER trg_payment_orders_updated_at BEFORE UPDATE ON public.payment_orders FOR EACH ROW EXECUTE FUNCTION set_updated_at();

CREATE TRIGGER trg_profiles_updated_at BEFORE UPDATE ON public.profiles FOR EACH ROW EXECUTE FUNCTION set_updated_at();

ALTER TABLE public.account_entitlements ENABLE ROW LEVEL SECURITY;

ALTER TABLE public.characters ENABLE ROW LEVEL SECURITY;

ALTER TABLE public.payment_orders ENABLE ROW LEVEL SECURITY;

ALTER TABLE public.profiles ENABLE ROW LEVEL SECURITY;

ALTER TABLE public.promo_codes ENABLE ROW LEVEL SECURITY;

ALTER TABLE public.promo_redemptions ENABLE ROW LEVEL SECURITY;

ALTER TABLE public.season_pass_claims ENABLE ROW LEVEL SECURITY;

ALTER TABLE public.season_mission_claims ENABLE ROW LEVEL SECURITY;

ALTER TABLE public.season_missions ENABLE ROW LEVEL SECURITY;

ALTER TABLE public.seasons ENABLE ROW LEVEL SECURITY;

ALTER TABLE public.store_products ENABLE ROW LEVEL SECURITY;

CREATE POLICY entitlements_select_own ON public.account_entitlements AS PERMISSIVE FOR SELECT TO authenticated USING ((( SELECT auth.uid() AS uid) = user_id));

CREATE POLICY characters_delete_own ON public.characters AS PERMISSIVE FOR DELETE TO authenticated USING ((( SELECT auth.uid() AS uid) = user_id));

CREATE POLICY characters_insert_own ON public.characters AS PERMISSIVE FOR INSERT TO authenticated WITH CHECK ((( SELECT auth.uid() AS uid) = user_id));

CREATE POLICY characters_select_own ON public.characters AS PERMISSIVE FOR SELECT TO authenticated USING ((( SELECT auth.uid() AS uid) = user_id));

CREATE POLICY characters_update_own ON public.characters AS PERMISSIVE FOR UPDATE TO authenticated USING ((( SELECT auth.uid() AS uid) = user_id)) WITH CHECK ((( SELECT auth.uid() AS uid) = user_id));

CREATE POLICY payment_orders_select_own ON public.payment_orders AS PERMISSIVE FOR SELECT TO authenticated USING ((( SELECT auth.uid() AS uid) = user_id));

CREATE POLICY profiles_insert_own ON public.profiles AS PERMISSIVE FOR INSERT TO authenticated WITH CHECK ((( SELECT auth.uid() AS uid) = id));

CREATE POLICY profiles_select_own ON public.profiles AS PERMISSIVE FOR SELECT TO authenticated USING ((( SELECT auth.uid() AS uid) = id));

CREATE POLICY profiles_update_own ON public.profiles AS PERMISSIVE FOR UPDATE TO authenticated USING ((( SELECT auth.uid() AS uid) = id)) WITH CHECK ((( SELECT auth.uid() AS uid) = id));

CREATE POLICY season_claims_select_own ON public.season_pass_claims AS PERMISSIVE FOR SELECT TO authenticated USING ((( SELECT auth.uid() AS uid) = user_id));

CREATE POLICY season_mission_claims_select_own ON public.season_mission_claims AS PERMISSIVE FOR SELECT TO authenticated USING ((( SELECT auth.uid() AS uid) = user_id));

CREATE POLICY season_missions_public_read ON public.season_missions AS PERMISSIVE FOR SELECT TO anon, authenticated USING (true);

CREATE POLICY seasons_public_read ON public.seasons AS PERMISSIVE FOR SELECT TO anon, authenticated USING (true);

CREATE POLICY store_products_public_read ON public.store_products AS PERMISSIVE FOR SELECT TO anon, authenticated USING ((active = true));

REVOKE ALL ON TABLE public.account_entitlements FROM PUBLIC, anon, authenticated, service_role;
GRANT DELETE, INSERT, MAINTAIN, REFERENCES, SELECT, TRIGGER, TRUNCATE, UPDATE ON TABLE public.account_entitlements TO anon;
GRANT DELETE, INSERT, MAINTAIN, REFERENCES, SELECT, TRIGGER, TRUNCATE, UPDATE ON TABLE public.account_entitlements TO authenticated;
GRANT DELETE, INSERT, MAINTAIN, REFERENCES, SELECT, TRIGGER, TRUNCATE, UPDATE ON TABLE public.account_entitlements TO service_role;

REVOKE ALL ON TABLE public.characters FROM PUBLIC, anon, authenticated, service_role;
GRANT DELETE, INSERT, MAINTAIN, REFERENCES, SELECT, TRIGGER, TRUNCATE, UPDATE ON TABLE public.characters TO anon;
GRANT DELETE, INSERT, MAINTAIN, REFERENCES, SELECT, TRIGGER, TRUNCATE, UPDATE ON TABLE public.characters TO authenticated;
GRANT DELETE, INSERT, MAINTAIN, REFERENCES, SELECT, TRIGGER, TRUNCATE, UPDATE ON TABLE public.characters TO service_role;

REVOKE ALL ON TABLE public.payment_orders FROM PUBLIC, anon, authenticated, service_role;
GRANT DELETE, INSERT, MAINTAIN, REFERENCES, SELECT, TRIGGER, TRUNCATE, UPDATE ON TABLE public.payment_orders TO anon;
GRANT DELETE, INSERT, MAINTAIN, REFERENCES, SELECT, TRIGGER, TRUNCATE, UPDATE ON TABLE public.payment_orders TO authenticated;
GRANT DELETE, INSERT, MAINTAIN, REFERENCES, SELECT, TRIGGER, TRUNCATE, UPDATE ON TABLE public.payment_orders TO service_role;

REVOKE ALL ON TABLE public.profiles FROM PUBLIC, anon, authenticated, service_role;
GRANT DELETE, INSERT, MAINTAIN, REFERENCES, SELECT, TRIGGER, TRUNCATE, UPDATE ON TABLE public.profiles TO anon;
GRANT DELETE, INSERT, MAINTAIN, REFERENCES, SELECT, TRIGGER, TRUNCATE, UPDATE ON TABLE public.profiles TO authenticated;
GRANT DELETE, INSERT, MAINTAIN, REFERENCES, SELECT, TRIGGER, TRUNCATE, UPDATE ON TABLE public.profiles TO service_role;

REVOKE ALL ON TABLE public.promo_codes FROM PUBLIC, anon, authenticated, service_role;
GRANT DELETE, INSERT, MAINTAIN, REFERENCES, SELECT, TRIGGER, TRUNCATE, UPDATE ON TABLE public.promo_codes TO anon;
GRANT DELETE, INSERT, MAINTAIN, REFERENCES, SELECT, TRIGGER, TRUNCATE, UPDATE ON TABLE public.promo_codes TO authenticated;
GRANT DELETE, INSERT, MAINTAIN, REFERENCES, SELECT, TRIGGER, TRUNCATE, UPDATE ON TABLE public.promo_codes TO service_role;

REVOKE ALL ON TABLE public.promo_redemptions FROM PUBLIC, anon, authenticated, service_role;
GRANT DELETE, INSERT, MAINTAIN, REFERENCES, SELECT, TRIGGER, TRUNCATE, UPDATE ON TABLE public.promo_redemptions TO anon;
GRANT DELETE, INSERT, MAINTAIN, REFERENCES, SELECT, TRIGGER, TRUNCATE, UPDATE ON TABLE public.promo_redemptions TO authenticated;
GRANT DELETE, INSERT, MAINTAIN, REFERENCES, SELECT, TRIGGER, TRUNCATE, UPDATE ON TABLE public.promo_redemptions TO service_role;

REVOKE ALL ON TABLE public.season_pass_claims FROM PUBLIC, anon, authenticated, service_role;
GRANT DELETE, INSERT, MAINTAIN, REFERENCES, SELECT, TRIGGER, TRUNCATE, UPDATE ON TABLE public.season_pass_claims TO anon;
GRANT DELETE, INSERT, MAINTAIN, REFERENCES, SELECT, TRIGGER, TRUNCATE, UPDATE ON TABLE public.season_pass_claims TO authenticated;
GRANT DELETE, INSERT, MAINTAIN, REFERENCES, SELECT, TRIGGER, TRUNCATE, UPDATE ON TABLE public.season_pass_claims TO service_role;

REVOKE ALL ON TABLE public.store_products FROM PUBLIC, anon, authenticated, service_role;
GRANT DELETE, INSERT, MAINTAIN, REFERENCES, SELECT, TRIGGER, TRUNCATE, UPDATE ON TABLE public.store_products TO anon;
GRANT DELETE, INSERT, MAINTAIN, REFERENCES, SELECT, TRIGGER, TRUNCATE, UPDATE ON TABLE public.store_products TO authenticated;
GRANT DELETE, INSERT, MAINTAIN, REFERENCES, SELECT, TRIGGER, TRUNCATE, UPDATE ON TABLE public.store_products TO service_role;

REVOKE ALL ON TABLE public.season_mission_claims FROM PUBLIC, anon, authenticated, service_role;
GRANT SELECT ON TABLE public.season_mission_claims TO authenticated;
GRANT ALL ON TABLE public.season_mission_claims TO service_role;

REVOKE ALL ON TABLE public.season_missions FROM PUBLIC, anon, authenticated, service_role;
GRANT SELECT ON TABLE public.season_missions TO anon, authenticated;
GRANT ALL ON TABLE public.season_missions TO service_role;

REVOKE ALL ON TABLE public.seasons FROM PUBLIC, anon, authenticated, service_role;
GRANT SELECT ON TABLE public.seasons TO anon, authenticated;
GRANT ALL ON TABLE public.seasons TO service_role;

REVOKE ALL ON ROUTINE public.complete_season_missions(p_ids text[]) FROM PUBLIC, anon, authenticated, service_role;
GRANT EXECUTE ON ROUTINE public.complete_season_missions(p_ids text[]) TO authenticated, service_role;

REVOKE ALL ON ROUTINE public.season_mission_period(p_kind text) FROM PUBLIC, anon, authenticated, service_role;
GRANT EXECUTE ON ROUTINE public.season_mission_period(p_kind text) TO service_role;

REVOKE ALL ON ROUTINE public.season_pass_level(p_xp integer) FROM PUBLIC, anon, authenticated, service_role;
GRANT EXECUTE ON ROUTINE public.season_pass_level(p_xp integer) TO service_role;

REVOKE ALL ON ROUTINE public.add_season_xp(p_delta integer) FROM PUBLIC, anon, authenticated, service_role;
GRANT EXECUTE ON ROUTINE public.add_season_xp(p_delta integer) TO authenticated;
GRANT EXECUTE ON ROUTINE public.add_season_xp(p_delta integer) TO service_role;

REVOKE ALL ON ROUTINE public.claim_season_reward(p_tier integer, p_track text) FROM PUBLIC, anon, authenticated, service_role;
GRANT EXECUTE ON ROUTINE public.claim_season_reward(p_tier integer, p_track text) TO authenticated;
GRANT EXECUTE ON ROUTINE public.claim_season_reward(p_tier integer, p_track text) TO service_role;

REVOKE ALL ON ROUTINE public.consume_entitlement_item(p_kind text) FROM PUBLIC, anon, authenticated, service_role;
GRANT EXECUTE ON ROUTINE public.consume_entitlement_item(p_kind text) TO authenticated;
GRANT EXECUTE ON ROUTINE public.consume_entitlement_item(p_kind text) TO service_role;

REVOKE ALL ON ROUTINE public.equip_aura(p_aura_id text) FROM PUBLIC, anon, authenticated, service_role;
GRANT EXECUTE ON ROUTINE public.equip_aura(p_aura_id text) TO authenticated;
GRANT EXECUTE ON ROUTINE public.equip_aura(p_aura_id text) TO service_role;

REVOKE ALL ON ROUTINE public.fulfill_asaas_payment(p_asaas_payment_id text) FROM PUBLIC, anon, authenticated, service_role;
GRANT EXECUTE ON ROUTINE public.fulfill_asaas_payment(p_asaas_payment_id text) TO service_role;

REVOKE ALL ON ROUTINE public.get_global_leaderboard(p_limit integer) FROM PUBLIC, anon, authenticated, service_role;
GRANT EXECUTE ON ROUTINE public.get_global_leaderboard(p_limit integer) TO anon;
GRANT EXECUTE ON ROUTINE public.get_global_leaderboard(p_limit integer) TO authenticated;
GRANT EXECUTE ON ROUTINE public.get_global_leaderboard(p_limit integer) TO service_role;

REVOKE ALL ON ROUTINE public.get_global_leaderboard_v2(p_limit integer) FROM PUBLIC, anon, authenticated, service_role;
GRANT EXECUTE ON ROUTINE public.get_global_leaderboard_v2(p_limit integer) TO anon;
GRANT EXECUTE ON ROUTINE public.get_global_leaderboard_v2(p_limit integer) TO authenticated;
GRANT EXECUTE ON ROUTINE public.get_global_leaderboard_v2(p_limit integer) TO service_role;

REVOKE ALL ON ROUTINE public.get_my_monetization_state() FROM PUBLIC, anon, authenticated, service_role;
GRANT EXECUTE ON ROUTINE public.get_my_monetization_state() TO authenticated;
GRANT EXECUTE ON ROUTINE public.get_my_monetization_state() TO service_role;

REVOKE ALL ON ROUTINE public.handle_new_user() FROM PUBLIC, anon, authenticated, service_role;
GRANT EXECUTE ON ROUTINE public.handle_new_user() TO service_role;

REVOKE ALL ON ROUTINE public.paid_chests_enabled() FROM PUBLIC, anon, authenticated, service_role;

REVOKE ALL ON ROUTINE public.redeem_promo_code(p_code text) FROM PUBLIC, anon, authenticated, service_role;
GRANT EXECUTE ON ROUTINE public.redeem_promo_code(p_code text) TO authenticated;
GRANT EXECUTE ON ROUTINE public.redeem_promo_code(p_code text) TO service_role;

REVOKE ALL ON ROUTINE public.refund_asaas_payment(p_asaas_payment_id text) FROM PUBLIC, anon, authenticated, service_role;
GRANT EXECUTE ON ROUTINE public.refund_asaas_payment(p_asaas_payment_id text) TO service_role;

REVOKE ALL ON ROUTINE public.set_updated_at() FROM PUBLIC, anon, authenticated, service_role;
GRANT EXECUTE ON ROUTINE public.set_updated_at() TO service_role;

REVOKE ALL ON ROUTINE public.spend_grimshards(p_item_id text) FROM PUBLIC, anon, authenticated, service_role;
GRANT EXECUTE ON ROUTINE public.spend_grimshards(p_item_id text) TO authenticated;
GRANT EXECUTE ON ROUTINE public.spend_grimshards(p_item_id text) TO service_role;

REVOKE ALL ON ROUTINE public.validate_character_save() FROM PUBLIC, anon, authenticated, service_role;
GRANT EXECUTE ON ROUTINE public.validate_character_save() TO service_role;

-- >>> chefe mundial (copiado de migrations/20261230_chefe_mundial.sql)
CREATE TABLE IF NOT EXISTS public.world_bosses (
  id text PRIMARY KEY,                 -- data da sexta-feira do evento, AAAA-MM-DD
  starts_at timestamp with time zone NOT NULL,
  ends_at timestamp with time zone NOT NULL,
  max_hp integer NOT NULL CHECK (max_hp > 0),
  hp integer NOT NULL CHECK (hp >= 0),
  defeated_at timestamp with time zone
);

CREATE TABLE IF NOT EXISTS public.world_boss_hits (
  id uuid DEFAULT gen_random_uuid() PRIMARY KEY,
  boss_id text NOT NULL REFERENCES public.world_bosses(id) ON DELETE CASCADE,
  user_id uuid NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
  day date NOT NULL,
  hero_name text NOT NULL,
  class_id text NOT NULL,
  hero_level integer NOT NULL,
  started_at timestamp with time zone DEFAULT now() NOT NULL,
  finished_at timestamp with time zone,
  points integer DEFAULT 0 NOT NULL CHECK (points >= 0)
);
CREATE INDEX IF NOT EXISTS idx_world_boss_hits_boss_user ON public.world_boss_hits USING btree (boss_id, user_id);

CREATE TABLE IF NOT EXISTS public.world_boss_claims (
  boss_id text NOT NULL REFERENCES public.world_bosses(id) ON DELETE CASCADE,
  user_id uuid NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
  claimed_at timestamp with time zone DEFAULT now() NOT NULL,
  PRIMARY KEY (boss_id, user_id)
);

-- Ninguém lê nem escreve direto nas tabelas: tudo passa pelas funções abaixo.
ALTER TABLE public.world_bosses ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.world_boss_hits ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.world_boss_claims ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON TABLE public.world_bosses, public.world_boss_hits, public.world_boss_claims FROM PUBLIC, anon, authenticated, service_role;
GRANT ALL ON TABLE public.world_bosses, public.world_boss_hits, public.world_boss_claims TO service_role;

-- Início do evento mais recente: a última sexta às 18:00, no horário de Brasília.
CREATE OR REPLACE FUNCTION public.world_boss_start(p_at timestamp with time zone)
 RETURNS timestamp with time zone
 LANGUAGE sql
 STABLE
 SET search_path TO ''
AS $function$
  SELECT (date_trunc('week', (p_at AT TIME ZONE 'America/Sao_Paulo') - interval '4 days 18 hours') + interval '4 days 18 hours') AT TIME ZONE 'America/Sao_Paulo'
$function$
;

-- Placar final de uma conta em um evento, usado para mostrar e para pagar o prêmio.
CREATE OR REPLACE FUNCTION public.world_boss_result(p_boss_id text, p_user uuid)
 RETURNS jsonb
 LANGUAGE sql
 STABLE
 SET search_path TO ''
AS $function$
  WITH placar AS (
    SELECT h.user_id, SUM(h.points)::integer AS points, COUNT(*)::integer AS attacks,
           RANK() OVER (ORDER BY SUM(h.points) DESC)::integer AS pos,
           (COUNT(*) OVER ())::integer AS total
    FROM public.world_boss_hits h
    WHERE h.boss_id = p_boss_id AND h.finished_at IS NOT NULL
    GROUP BY h.user_id
  )
  -- Destaque: até 3 heróis, e nunca mais do que um a cada quatro participantes.
  SELECT jsonb_build_object('boss_id', b.id, 'defeated', b.defeated_at IS NOT NULL, 'points', p.points, 'attacks', p.attacks,
      'rank', p.pos, 'participants', p.total, 'top', p.pos <= GREATEST(1, LEAST(3, p.total / 4)))
  FROM placar p JOIN public.world_bosses b ON b.id = p_boss_id
  WHERE p.user_id = p_user
$function$
;

CREATE OR REPLACE FUNCTION public.get_world_boss()
 RETURNS jsonb
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO ''
AS $function$
DECLARE
  v_uid UUID := auth.uid();
  v_start TIMESTAMPTZ := public.world_boss_start(NOW());
  v_end TIMESTAMPTZ;
  v_id TEXT;
  v_boss public.world_bosses%ROWTYPE;
  v_active INTEGER;
  v_today DATE := (NOW() AT TIME ZONE 'America/Sao_Paulo')::date;
BEGIN
  IF v_uid IS NULL THEN RAISE EXCEPTION 'Não autenticado'; END IF;
  v_id := to_char(v_start AT TIME ZONE 'America/Sao_Paulo', 'YYYY-MM-DD');
  v_end := ((v_start AT TIME ZONE 'America/Sao_Paulo') + interval '2 days 6 hours') AT TIME ZONE 'America/Sao_Paulo';

  -- O primeiro jogador a abrir a tela no fim de semana acorda o Titã.
  -- A vida acompanha quantas contas jogaram nos últimos 7 dias: 3.500 pontos por conta.
  IF NOW() < v_end AND NOT EXISTS (SELECT 1 FROM public.world_bosses WHERE id = v_id) THEN
    SELECT COUNT(DISTINCT user_id) INTO v_active FROM public.characters WHERE updated_at > NOW() - interval '7 days';
    INSERT INTO public.world_bosses (id, starts_at, ends_at, max_hp, hp)
    VALUES (v_id, v_start, v_end, GREATEST(v_active, 1) * 3500, GREATEST(v_active, 1) * 3500)
    ON CONFLICT (id) DO NOTHING;
  END IF;
  SELECT * INTO v_boss FROM public.world_bosses WHERE id = v_id;

  RETURN jsonb_build_object(
    'server_now', NOW(),
    'open', v_boss.id IS NOT NULL AND NOW() < v_end,
    'next_start', ((v_start AT TIME ZONE 'America/Sao_Paulo') + interval '7 days') AT TIME ZONE 'America/Sao_Paulo',
    'boss', CASE WHEN v_boss.id IS NOT NULL THEN to_jsonb(v_boss) END,
    'attacks_today', (SELECT COUNT(*) FROM public.world_boss_hits WHERE boss_id = v_id AND user_id = v_uid AND day = v_today),
    'has_open_attack', EXISTS (SELECT 1 FROM public.world_boss_hits WHERE boss_id = v_id AND user_id = v_uid AND finished_at IS NULL),
    'attacks_per_day', 3,
    'mine', public.world_boss_result(v_id, v_uid),
    'top', (SELECT COALESCE(jsonb_agg(jsonb_build_object('name', t.hero_name, 'class_id', t.class_id, 'level', t.hero_level, 'points', t.points, 'me', t.user_id = v_uid) ORDER BY t.points DESC), '[]'::jsonb)
      FROM (SELECT h.user_id, SUM(h.points)::integer AS points,
              (array_agg(h.hero_name ORDER BY h.finished_at DESC))[1] AS hero_name,
              (array_agg(h.class_id ORDER BY h.finished_at DESC))[1] AS class_id,
              (array_agg(h.hero_level ORDER BY h.finished_at DESC))[1] AS hero_level
            FROM public.world_boss_hits h WHERE h.boss_id = v_id AND h.finished_at IS NOT NULL
            GROUP BY h.user_id ORDER BY 2 DESC LIMIT 10) t),
    -- Prêmio mais recente ainda não resgatado
    'pending', (SELECT public.world_boss_result(b.id, v_uid) FROM public.world_bosses b
      WHERE NOW() >= b.ends_at + interval '10 minutes'
        AND EXISTS (SELECT 1 FROM public.world_boss_hits h WHERE h.boss_id = b.id AND h.user_id = v_uid AND h.finished_at IS NOT NULL)
        AND NOT EXISTS (SELECT 1 FROM public.world_boss_claims c WHERE c.boss_id = b.id AND c.user_id = v_uid)
      ORDER BY b.ends_at DESC LIMIT 1));
END;
$function$
;

CREATE OR REPLACE FUNCTION public.start_world_boss_attack(p_slot_id text)
 RETURNS jsonb
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO ''
AS $function$
DECLARE
  v_uid UUID := auth.uid();
  v_boss public.world_bosses%ROWTYPE;
  v_hero public.characters%ROWTYPE;
  v_today DATE := (NOW() AT TIME ZONE 'America/Sao_Paulo')::date;
  v_hit UUID;
BEGIN
  IF v_uid IS NULL THEN RAISE EXCEPTION 'Não autenticado'; END IF;
  SELECT * INTO v_boss FROM public.world_bosses WHERE NOW() >= starts_at AND NOW() < ends_at ORDER BY starts_at DESC LIMIT 1;
  IF v_boss.id IS NULL THEN RAISE EXCEPTION 'O Titã está adormecido. Volte na sexta-feira às 18h.'; END IF;
  SELECT * INTO v_hero FROM public.characters WHERE user_id = v_uid AND slot_id = p_slot_id;
  IF v_hero.id IS NULL THEN RAISE EXCEPTION 'Salve o seu herói na nuvem antes de enfrentar o Titã.'; END IF;

  -- Uma conta por vez, para dois cliques ou duas abas não passarem do limite do dia.
  PERFORM pg_advisory_xact_lock(hashtextextended('world_boss:' || v_uid::text, 0));

  -- Quem fechou o jogo no meio da luta recomeça o mesmo ataque, sem gastar outro.
  SELECT id INTO v_hit FROM public.world_boss_hits WHERE boss_id = v_boss.id AND user_id = v_uid AND finished_at IS NULL ORDER BY started_at LIMIT 1;
  IF v_hit IS NOT NULL THEN
    UPDATE public.world_boss_hits SET started_at = NOW(), hero_name = v_hero.name, class_id = v_hero.class_id, hero_level = v_hero.level WHERE id = v_hit;
  ELSE
    IF (SELECT COUNT(*) FROM public.world_boss_hits WHERE boss_id = v_boss.id AND user_id = v_uid AND day = v_today) >= 3 THEN
      RAISE EXCEPTION 'Você já usou os 3 ataques de hoje.';
    END IF;
    INSERT INTO public.world_boss_hits (boss_id, user_id, day, hero_name, class_id, hero_level)
    VALUES (v_boss.id, v_uid, v_today, v_hero.name, v_hero.class_id, v_hero.level) RETURNING id INTO v_hit;
  END IF;
  RETURN jsonb_build_object('attack_id', v_hit, 'hp', v_boss.hp, 'max_hp', v_boss.max_hp);
END;
$function$
;

CREATE OR REPLACE FUNCTION public.finish_world_boss_attack(p_attack_id uuid, p_points integer)
 RETURNS jsonb
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO ''
AS $function$
DECLARE
  v_uid UUID := auth.uid();
  v_hit public.world_boss_hits%ROWTYPE;
  v_boss public.world_bosses%ROWTYPE;
  v_points INTEGER := LEAST(GREATEST(COALESCE(p_points, 0), 0), 2500);
BEGIN
  IF v_uid IS NULL THEN RAISE EXCEPTION 'Não autenticado'; END IF;
  SELECT * INTO v_hit FROM public.world_boss_hits WHERE id = p_attack_id AND user_id = v_uid FOR UPDATE;
  IF v_hit.id IS NULL THEN RAISE EXCEPTION 'Ataque não encontrado.'; END IF;
  SELECT * INTO v_boss FROM public.world_bosses WHERE id = v_hit.boss_id FOR UPDATE;

  -- Reenvio do mesmo ataque (conexão que caiu) não soma de novo.
  IF v_hit.finished_at IS NULL THEN
    IF NOW() >= v_boss.ends_at + interval '10 minutes' THEN RAISE EXCEPTION 'O fim de semana do Titã já terminou.'; END IF;
    IF NOW() < v_hit.started_at + interval '2 seconds' THEN RAISE EXCEPTION 'Ataque rápido demais.'; END IF;
    UPDATE public.world_boss_hits SET finished_at = NOW(), points = v_points WHERE id = v_hit.id;
    UPDATE public.world_bosses SET hp = GREATEST(0, hp - v_points),
      defeated_at = CASE WHEN defeated_at IS NULL AND hp - v_points <= 0 THEN NOW() ELSE defeated_at END
    WHERE id = v_boss.id;
  END IF;
  RETURN public.get_world_boss();
END;
$function$
;

CREATE OR REPLACE FUNCTION public.claim_world_boss_reward(p_boss_id text)
 RETURNS jsonb
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO ''
AS $function$
DECLARE
  v_uid UUID := auth.uid();
  v_res JSONB;
  v_won BOOLEAN;
  v_top BOOLEAN;
BEGIN
  IF v_uid IS NULL THEN RAISE EXCEPTION 'Não autenticado'; END IF;
  IF NOT EXISTS (SELECT 1 FROM public.world_bosses WHERE id = p_boss_id AND NOW() >= ends_at + interval '10 minutes') THEN
    RAISE EXCEPTION 'O prêmio sai quando o fim de semana do Titã terminar.';
  END IF;
  v_res := public.world_boss_result(p_boss_id, v_uid);
  IF v_res IS NULL THEN RAISE EXCEPTION 'Você não enfrentou este Titã.'; END IF;
  INSERT INTO public.world_boss_claims (boss_id, user_id) VALUES (p_boss_id, v_uid) ON CONFLICT DO NOTHING;
  IF NOT FOUND THEN RAISE EXCEPTION 'Prêmio já resgatado.'; END IF;

  v_won := (v_res->>'defeated')::boolean;
  v_top := (v_res->>'top')::boolean;
  -- gold é a base: o jogo aumenta conforme o nível do herói. item é a raridade mínima do item garantido.
  RETURN v_res || jsonb_build_object(
    'gold', CASE WHEN v_won THEN 2000 ELSE 1000 END,
    'astral_shards', CASE WHEN v_won THEN 15 ELSE 6 END + CASE WHEN v_top THEN 10 ELSE 0 END,
    'item', CASE WHEN NOT v_won THEN NULL WHEN v_top THEN 'epic' WHEN (v_res->>'attacks')::integer >= 3 THEN 'rare' END);
END;
$function$
;

REVOKE ALL ON ROUTINE public.world_boss_start(timestamp with time zone), public.world_boss_result(text, uuid), public.get_world_boss(), public.start_world_boss_attack(text), public.finish_world_boss_attack(uuid, integer), public.claim_world_boss_reward(text) FROM PUBLIC, anon, authenticated, service_role;
GRANT EXECUTE ON ROUTINE public.get_world_boss(), public.start_world_boss_attack(text), public.finish_world_boss_attack(uuid, integer), public.claim_world_boss_reward(text) TO authenticated, service_role;
GRANT EXECUTE ON ROUTINE public.world_boss_start(timestamp with time zone), public.world_boss_result(text, uuid) TO service_role;
-- <<< chefe mundial

-- >>> retorno dos jogadores (copiado de migrations/20261230_retorno_dos_jogadores.sql)
-- Uma linha por conta e por dia jogado (dia no horário de Brasília). É tudo o que a medição guarda.
CREATE TABLE IF NOT EXISTS public.player_days (
  user_id uuid NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
  day date NOT NULL,
  first_seen_at timestamp with time zone DEFAULT now() NOT NULL,
  opened_store boolean DEFAULT false NOT NULL,
  PRIMARY KEY (user_id, day)
);
CREATE INDEX IF NOT EXISTS idx_player_days_day ON public.player_days USING btree (day);

-- Ninguém lê nem escreve direto na tabela: o jogo só registra a própria visita, pela função abaixo.
ALTER TABLE public.player_days ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON TABLE public.player_days FROM PUBLIC, anon, authenticated, service_role;
GRANT ALL ON TABLE public.player_days TO service_role;

CREATE OR REPLACE FUNCTION public.record_visit(p_opened_store boolean DEFAULT false)
 RETURNS void
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO ''
AS $function$
DECLARE
  v_uid UUID := auth.uid();
BEGIN
  IF v_uid IS NULL THEN RAISE EXCEPTION 'Não autenticado'; END IF;
  INSERT INTO public.player_days AS d (user_id, day, opened_store)
  VALUES (v_uid, (NOW() AT TIME ZONE 'America/Sao_Paulo')::date, COALESCE(p_opened_store, FALSE))
  ON CONFLICT (user_id, day) DO UPDATE SET opened_store = TRUE
  WHERE EXCLUDED.opened_store AND NOT d.opened_store;
END;
$function$
;

-- Uma linha por dia, do mais recente para o mais antigo.
-- "novos" são contas criadas depois que a medição começou, contadas no primeiro dia em que jogaram.
-- "voltaram_dN" é a parte desses novos que jogou exatamente N dias depois; fica vazio até esse dia terminar.
CREATE OR REPLACE FUNCTION public.player_report(p_days integer DEFAULT 60)
 RETURNS TABLE (dia date, jogadores bigint, contas_criadas bigint, novos bigint,
   voltaram_d1 text, voltaram_d7 text, voltaram_d30 text,
   abriram_loja bigint, geraram_cobranca bigint, pagaram bigint)
 LANGUAGE sql
 STABLE
 SET search_path TO ''
AS $function$
  WITH inicio AS (
    SELECT MIN(first_seen_at) AS em, (NOW() AT TIME ZONE 'America/Sao_Paulo')::date AS hoje FROM public.player_days
  ), dias AS (
    SELECT g::date AS dia FROM inicio, generate_series(
      GREATEST((em AT TIME ZONE 'America/Sao_Paulo')::date, hoje - GREATEST(p_days, 1) + 1)::timestamp, hoje::timestamp, interval '1 day') g
  ), visitas AS (
    SELECT day, COUNT(*) AS jogadores, COUNT(*) FILTER (WHERE opened_store) AS loja FROM public.player_days GROUP BY day
  ), contas AS (
    SELECT (created_at AT TIME ZONE 'America/Sao_Paulo')::date AS day, COUNT(*) AS total FROM auth.users GROUP BY 1
  ), estreia AS (
    SELECT p.user_id, MIN(p.day) AS day
    FROM public.player_days p JOIN auth.users u ON u.id = p.user_id CROSS JOIN inicio
    WHERE u.created_at >= inicio.em GROUP BY p.user_id
  ), grupo AS (
    SELECT e.day, COUNT(*) AS novos, COUNT(d1.day) AS d1, COUNT(d7.day) AS d7, COUNT(d30.day) AS d30
    FROM estreia e
    LEFT JOIN public.player_days d1 ON d1.user_id = e.user_id AND d1.day = e.day + 1
    LEFT JOIN public.player_days d7 ON d7.user_id = e.user_id AND d7.day = e.day + 7
    LEFT JOIN public.player_days d30 ON d30.user_id = e.user_id AND d30.day = e.day + 30
    GROUP BY e.day
  ), cobrancas AS (
    SELECT (created_at AT TIME ZONE 'America/Sao_Paulo')::date AS day, COUNT(DISTINCT user_id) AS total FROM public.payment_orders GROUP BY 1
  ), pagos AS (
    SELECT (paid_at AT TIME ZONE 'America/Sao_Paulo')::date AS day, COUNT(DISTINCT user_id) AS total
    FROM public.payment_orders WHERE paid_at IS NOT NULL GROUP BY 1
  )
  SELECT d.dia, COALESCE(v.jogadores, 0), COALESCE(c.total, 0), COALESCE(g.novos, 0),
    CASE WHEN d.dia + 1 < i.hoje THEN ROUND(100.0 * g.d1 / g.novos) || '% (' || g.d1 || ')' END,
    CASE WHEN d.dia + 7 < i.hoje THEN ROUND(100.0 * g.d7 / g.novos) || '% (' || g.d7 || ')' END,
    CASE WHEN d.dia + 30 < i.hoje THEN ROUND(100.0 * g.d30 / g.novos) || '% (' || g.d30 || ')' END,
    COALESCE(v.loja, 0), COALESCE(o.total, 0), COALESCE(p.total, 0)
  FROM dias d CROSS JOIN inicio i
  LEFT JOIN visitas v ON v.day = d.dia
  LEFT JOIN contas c ON c.day = d.dia
  LEFT JOIN grupo g ON g.day = d.dia
  LEFT JOIN cobrancas o ON o.day = d.dia
  LEFT JOIN pagos p ON p.day = d.dia
  ORDER BY d.dia DESC;
$function$
;

REVOKE ALL ON ROUTINE public.record_visit(boolean), public.player_report(integer) FROM PUBLIC, anon, authenticated, service_role;
GRANT EXECUTE ON ROUTINE public.record_visit(boolean) TO authenticated, service_role;
-- <<< retorno dos jogadores

-- >>> Paragon e era dos saves (copiado de migrations/20261231_paragon.sql)
ALTER TABLE public.characters ADD COLUMN IF NOT EXISTS paragon integer DEFAULT 0 NOT NULL;

-- Era atual dos saves. O reset troca este número; o jogo recomeça todo herói salvo em uma era anterior.
-- Só é criada se ainda não existir, para rodar este arquivo de novo nunca desfazer um reset.
DO $do$
BEGIN
  IF to_regprocedure('public.save_era()') IS NULL THEN
    CREATE FUNCTION public.save_era() RETURNS integer LANGUAGE sql STABLE SET search_path TO '' AS 'SELECT 1';
  END IF;
END
$do$;
REVOKE ALL ON ROUTINE public.save_era() FROM PUBLIC, anon, authenticated, service_role;
GRANT EXECUTE ON ROUTINE public.save_era() TO anon, authenticated, service_role;

CREATE OR REPLACE FUNCTION public.validate_character_save()
 RETURNS trigger
 LANGUAGE plpgsql
 SET search_path TO ''
AS $function$
DECLARE
  v_max_power INTEGER;
  v_era JSONB := NEW.save_data->'era';
  v_level JSONB := NEW.save_data#>'{paragon,level}';
  v_points JSONB := NEW.save_data#>'{paragon,points}';
  v_ok BOOLEAN;
BEGIN
  -- Página aberta desde antes do reset, ou save antigo guardado no navegador: não volta para o banco.
  IF (CASE WHEN jsonb_typeof(v_era) = 'number' THEN (v_era#>>'{}')::numeric ELSE 1 END) < public.save_era() THEN
    RAISE EXCEPTION 'SAVE_DE_ERA_ANTERIOR: recarregue a página para continuar.';
  END IF;

  NEW.level := LEAST(GREATEST(NEW.level, 1), 100);
  NEW.rebirths := LEAST(GREATEST(NEW.rebirths, 0), 50);
  NEW.max_tower_floor := LEAST(GREATEST(NEW.max_tower_floor, 0), 500);
  NEW.elo := LEAST(GREATEST(NEW.elo, 0), 15000);

  -- Paragon: só no nível 100. O número vem do save, então páginas antigas continuam salvando.
  NEW.paragon := CASE WHEN NEW.level >= 100 AND jsonb_typeof(v_level) = 'number'
    THEN LEAST(GREATEST((v_level#>>'{}')::numeric, 0), 10000)::integer ELSE 0 END;
  -- Pontos: no máximo um por nível e dentro dos tetos. Par de GameData.paragon em index.html.
  IF jsonb_typeof(v_points) = 'object' AND v_points <> '{}'::jsonb THEN
    SELECT COALESCE(bool_and(jsonb_typeof(p.value) = 'number' AND p.key IN ('might', 'vigor', 'haste', 'insight', 'greed', 'fate')), TRUE)
      INTO v_ok FROM jsonb_each(v_points) p;
    IF v_ok THEN
      SELECT SUM((p.value#>>'{}')::numeric) <= NEW.paragon
         AND bool_and((p.value#>>'{}')::numeric BETWEEN 0 AND CASE WHEN p.key IN ('might', 'vigor') THEN 10000 ELSE 50 END)
        INTO v_ok FROM jsonb_each(v_points) p;
    END IF;
    IF NOT v_ok THEN NEW.save_data := jsonb_set(NEW.save_data, '{paragon,points}', '{}'::jsonb); END IF;
  END IF;

  v_max_power := LEAST((NEW.level * 1200 + 8000)::numeric * (1 + NEW.rebirths * 2) * (1 + NEW.paragon * 0.005), 2000000000)::integer;
  NEW.power := LEAST(GREATEST(NEW.power, 50), v_max_power);
  RETURN NEW;
END;
$function$
;

-- O ranking passa a devolver o nível Paragon. "rebirths" continua só para páginas antigas ainda abertas.
DROP FUNCTION IF EXISTS public.get_global_leaderboard_v2(integer);
CREATE FUNCTION public.get_global_leaderboard_v2(p_limit integer DEFAULT 50)
 RETURNS TABLE(id text, user_id uuid, slot_id text, name text, guild text, class_id text, lv integer, elo integer, power integer, tower integer, rebirths integer, rar text, arm_rar text, is_founder boolean, is_vip boolean, equipped_aura text, look text, paragon integer)
 LANGUAGE sql
 SECURITY DEFINER
 SET search_path TO ''
AS $function$
  SELECT
    'cloud_' || c.id::TEXT AS id, c.user_id, c.slot_id, c.name,
    COALESCE(NULLIF(p.display_name, ''), 'Nuvem') AS guild,
    c.class_id, c.level AS lv, c.elo, c.power, c.max_tower_floor AS tower, c.rebirths,
    c.weapon_rarity AS rar, c.armor_rarity AS arm_rar,
    COALESCE(e.is_founder, FALSE) AS is_founder,
    COALESCE(e.vip_until > NOW(), FALSE) AS is_vip,
    e.equipped_aura,
    CASE WHEN c.save_data->>'look' = 'f' THEN 'f' ELSE 'm' END AS look,
    c.paragon
  FROM public.characters c
  LEFT JOIN public.profiles p ON p.id = c.user_id
  LEFT JOIN public.account_entitlements e ON e.user_id = c.user_id
  ORDER BY c.elo DESC, c.power DESC
  LIMIT LEAST(GREATEST(p_limit, 1), 100);
$function$
;
REVOKE ALL ON ROUTINE public.get_global_leaderboard_v2(integer) FROM PUBLIC, anon, authenticated, service_role;
GRANT EXECUTE ON ROUTINE public.get_global_leaderboard_v2(integer) TO anon, authenticated, service_role;
-- <<< Paragon e era dos saves

-- >>> Pets (20261231_pets.sql)
-- Preço em Cristais dos pets à venda. Par de PETS em index.html: mude os dois juntos. A Raposinha de Brasa não se vende.
CREATE OR REPLACE FUNCTION public.pet_cost(p_pet_id text)
 RETURNS integer
 LANGUAGE sql
 IMMUTABLE
 SET search_path TO ''
AS $function$
  SELECT CASE p_pet_id
    WHEN 'ash_raven' THEN 200
    WHEN 'fox_frost' THEN 250
    WHEN 'fox_shadow' THEN 300
    WHEN 'spectral_wolf' THEN 350
    WHEN 'abyss_dragon' THEN 400
    WHEN 'venom_dragon' THEN 450
  END;
$function$
;

CREATE OR REPLACE FUNCTION public.equip_pet(p_pet_id text)
 RETURNS jsonb
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO ''
AS $function$
DECLARE
  v_uid UUID := auth.uid();
  v_ent public.account_entitlements%ROWTYPE;
BEGIN
  IF v_uid IS NULL THEN RAISE EXCEPTION 'Não autenticado'; END IF;
  INSERT INTO public.account_entitlements (user_id) VALUES (v_uid) ON CONFLICT (user_id) DO NOTHING;
  SELECT * INTO v_ent FROM public.account_entitlements WHERE user_id = v_uid FOR UPDATE;
  IF p_pet_id IS NOT NULL AND NOT (p_pet_id = ANY(v_ent.owned_pets)) THEN RAISE EXCEPTION 'Você ainda não tem este pet.'; END IF;
  UPDATE public.account_entitlements SET equipped_pet = p_pet_id WHERE user_id = v_uid RETURNING * INTO v_ent;
  RETURN to_jsonb(v_ent);
END;
$function$
;

-- Raposinha de Brasa: grátis para a conta que já venceu um Chefe de zona com qualquer herói.
CREATE OR REPLACE FUNCTION public.claim_free_pet()
 RETURNS jsonb
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO ''
AS $function$
DECLARE
  v_uid UUID := auth.uid();
  v_ent public.account_entitlements%ROWTYPE;
BEGIN
  IF v_uid IS NULL THEN RAISE EXCEPTION 'Não autenticado'; END IF;
  INSERT INTO public.account_entitlements (user_id) VALUES (v_uid) ON CONFLICT (user_id) DO NOTHING;
  SELECT * INTO v_ent FROM public.account_entitlements WHERE user_id = v_uid FOR UPDATE;
  IF 'fox_ember' = ANY(v_ent.owned_pets) THEN RETURN to_jsonb(v_ent); END IF;
  IF NOT EXISTS (SELECT 1 FROM public.characters c WHERE c.user_id = v_uid AND c.save_data#>'{world,bossesDefeated}' @> 'true'::jsonb) THEN
    RAISE EXCEPTION 'Vença o primeiro Chefe para ganhar a Raposinha de Brasa.';
  END IF;
  UPDATE public.account_entitlements SET owned_pets = array_append(owned_pets, 'fox_ember'), equipped_pet = COALESCE(equipped_pet, 'fox_ember')
  WHERE user_id = v_uid RETURNING * INTO v_ent;
  RETURN to_jsonb(v_ent);
END;
$function$
;

REVOKE ALL ON ROUTINE public.pet_cost(text), public.equip_pet(text), public.claim_free_pet() FROM PUBLIC, anon, authenticated, service_role;
GRANT EXECUTE ON ROUTINE public.equip_pet(text), public.claim_free_pet() TO authenticated, service_role;
GRANT EXECUTE ON ROUTINE public.pet_cost(text) TO service_role;
-- <<< Pets

-- >>> Ranking e missões no servidor (copiado de migrations/20270102_ranking_e_missoes_no_servidor.sql, sem a importação dos saves)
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

REVOKE ALL ON ROUTINE public.guard_character_elo(), public.pvp_win_gain(integer, integer, integer, integer, integer), public.pvp_lose_cost(integer, integer), public.pvp_settle(uuid, text), public.start_pvp_duel(text, text), public.finish_pvp_duel(uuid, boolean), public.season_progress_summary(uuid, text), public.season_progress_value(jsonb, text, text), public.report_season_progress(uuid, jsonb) FROM PUBLIC, anon, authenticated, service_role;
GRANT EXECUTE ON ROUTINE public.start_pvp_duel(text, text), public.finish_pvp_duel(uuid, boolean), public.report_season_progress(uuid, jsonb) TO authenticated, service_role;
-- <<< Ranking e missões no servidor

COMMIT;
