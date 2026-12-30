-- Espaços extras do Armário de Sets (além dos 2 grátis): 200, 300 e 500 Cristais, ou os três de uma vez por 800.
--
-- Como aplicar: Supabase, SQL Editor, colar o arquivo inteiro e executar. Pode ser executado mais de uma vez.
-- Nenhum dado é apagado. Enquanto não for aplicado, o jogo mostra "Em breve" no lugar da compra.

BEGIN;

ALTER TABLE public.account_entitlements ADD COLUMN IF NOT EXISTS extra_wardrobe_slots integer DEFAULT 0 NOT NULL;
ALTER TABLE public.account_entitlements DROP CONSTRAINT IF EXISTS account_entitlements_extra_wardrobe_slots_check;
ALTER TABLE public.account_entitlements ADD CONSTRAINT account_entitlements_extra_wardrobe_slots_check CHECK (((extra_wardrobe_slots >= 0) AND (extra_wardrobe_slots <= 3)));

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
    extra_wardrobe_slots = extra_wardrobe_slots + v_wardrobe,
    forge_protectors = CASE WHEN p_item_id = 'item_forge_shield' THEN forge_protectors + 1 ELSE forge_protectors END
  WHERE user_id = v_uid RETURNING * INTO v_ent;

  RETURN jsonb_build_object('ok', TRUE, 'grant_chest', v_grant_chest, 'entitlements', to_jsonb(v_ent));
END;
$function$;

COMMIT;
