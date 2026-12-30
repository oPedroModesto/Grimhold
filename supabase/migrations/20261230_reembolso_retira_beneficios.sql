-- Reembolso total: retira da conta o que o pedido entregou e impede crédito em dobro.
--
-- Como aplicar: Supabase, SQL Editor, colar o arquivo inteiro e executar. Pode ser executado
-- mais de uma vez. Só DEPOIS publique a Edge Function asaas-webhook, que chama a função nova.
-- Nenhum benefício é retirado ao executar este arquivo, só quando chegar um reembolso.
--
-- Regra para cristais já gastos: a conta fica devendo. O saldo fica negativo e os próximos
-- cristais (compra, passe ou cupom) abatem a dívida. spend_grimshards já recusa compras
-- sem saldo suficiente, então quem está devendo não consegue gastar.

BEGIN;

-- 1. Permite saldo negativo. Só as funções do servidor escrevem nesta tabela.
ALTER TABLE public.account_entitlements DROP CONSTRAINT IF EXISTS account_entitlements_grimshards_check;

-- 2. Guarda quanto foi creditado (a 1ª compra de cristais vale 2x) e quando foi estornado.
ALTER TABLE public.payment_orders ADD COLUMN IF NOT EXISTS credited_shards integer;
ALTER TABLE public.payment_orders ADD COLUMN IF NOT EXISTS benefits_revoked_at timestamp with time zone;

-- 3. Confirmação de pagamento: igual à anterior, mais a recusa de pedido reembolsado
--    e o registro de credited_shards.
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
$function$;

-- 4. Reembolso total. Pode ser chamada de novo para o mesmo pedido: só estorna uma vez.
--    Também serve para pedidos marcados como REFUNDED antes desta correção.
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
$function$;

-- Só o servidor (service_role) confirma pagamento ou reembolso
REVOKE ALL ON FUNCTION public.fulfill_asaas_payment(text) FROM PUBLIC, anon, authenticated;
REVOKE ALL ON FUNCTION public.refund_asaas_payment(text) FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION public.fulfill_asaas_payment(text) TO service_role;
GRANT EXECUTE ON FUNCTION public.refund_asaas_payment(text) TO service_role;

COMMIT;
