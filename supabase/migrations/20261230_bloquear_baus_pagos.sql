-- Bloqueia no servidor os baús obtidos com dinheiro (Cristais, pacotes, cupons e Passe).
-- Motivo: ECA Digital (Lei 15.211/2025, art. 20). Par do PAID_CHESTS_ENABLED em index.html.
--
-- Como aplicar: Supabase, SQL Editor, colar o arquivo inteiro e executar. Pode ser executado mais de uma vez.
-- Nenhum dado é apagado. Baús já ganhos continuam em account_entitlements.pending_chests.
--
-- Para liberar os baús (só com verificação de idade no ar), mude FALSE para TRUE em
-- paid_chests_enabled() e PAID_CHESTS_ENABLED para true em index.html.

BEGIN;

CREATE OR REPLACE FUNCTION public.paid_chests_enabled()
 RETURNS boolean
 LANGUAGE sql
 STABLE
 SET search_path TO ''
AS $function$ SELECT FALSE $function$;

REVOKE ALL ON FUNCTION public.paid_chests_enabled() FROM PUBLIC, anon, authenticated, service_role;

-- 1. Compra com Cristais: recusa o Baú Mítico antes de cobrar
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
  ELSIF p_item_id = 'item_mythic_chest' THEN
    IF NOT public.paid_chests_enabled() THEN RAISE EXCEPTION 'Baú indisponível no momento. Nenhum Cristal foi gasto.'; END IF;
    v_cost := 150; v_grant_chest := TRUE;
  ELSIF p_item_id = 'item_forge_shield' THEN v_cost := 90;
  ELSE RAISE EXCEPTION 'Item inválido na Loja de Cristais.'; END IF;

  IF v_ent.grimshards < v_cost THEN RAISE EXCEPTION 'Cristais insuficientes (necessário: % 💠).', v_cost; END IF;

  UPDATE public.account_entitlements SET
    grimshards = grimshards - v_cost,
    owned_auras = CASE WHEN p_item_id IN ('aura_crimson', 'aura_astral', 'aura_solar') THEN array_append(owned_auras, p_item_id) ELSE owned_auras END,
    equipped_aura = CASE WHEN p_item_id IN ('aura_crimson', 'aura_astral', 'aura_solar') THEN p_item_id ELSE equipped_aura END,
    boost_xp_until = CASE WHEN p_item_id = 'boost_xp_2h' THEN GREATEST(COALESCE(boost_xp_until, NOW()), NOW()) + INTERVAL '2 hours' ELSE boost_xp_until END,
    boost_luck_until = CASE WHEN p_item_id = 'boost_luck_2h' THEN GREATEST(COALESCE(boost_luck_until, NOW()), NOW()) + INTERVAL '2 hours' ELSE boost_luck_until END,
    extra_bag_slots = CASE WHEN p_item_id = 'qol_bag_20' THEN extra_bag_slots + 20 ELSE extra_bag_slots END,
    extra_char_slots = CASE WHEN p_item_id = 'qol_char_slot' THEN extra_char_slots + 1 ELSE extra_char_slots END,
    forge_protectors = CASE WHEN p_item_id = 'item_forge_shield' THEN forge_protectors + 1 ELSE forge_protectors END
  WHERE user_id = v_uid RETURNING * INTO v_ent;

  RETURN jsonb_build_object('ok', TRUE, 'grant_chest', v_grant_chest, 'entitlements', to_jsonb(v_ent));
END;
$function$;

-- 2. Abertura de baús guardados: recusa sem consumir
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
$function$;

-- 3. Passe Premium: entrega o resto da recompensa e guarda o baú na conta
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
  v_level := LEAST(20, 1 + FLOOR(v_ent.season_xp / 500));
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
$function$;

COMMIT;
