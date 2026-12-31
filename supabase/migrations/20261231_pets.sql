-- Pets: a Raposinha de Brasa é grátis ao vencer o primeiro Chefe, e os outros seis custam de 200 a 450 Cristais.
--
-- Como aplicar: Supabase, SQL Editor, colar o arquivo inteiro e executar. Pode ser executado mais de uma vez.
-- Nenhum dado é apagado. Enquanto não for aplicado, o jogo mostra os pets como "Em breve".

BEGIN;

ALTER TABLE public.account_entitlements ADD COLUMN IF NOT EXISTS owned_pets text[] DEFAULT ARRAY[]::text[] NOT NULL;
ALTER TABLE public.account_entitlements ADD COLUMN IF NOT EXISTS equipped_pet text;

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

-- Igual à versão anterior, com a compra de pets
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

COMMIT;
