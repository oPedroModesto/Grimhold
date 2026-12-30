-- Versão do herói (menino ou menina) no Ranking Global: a lista passa a dizer qual versão cada jogador escolheu.
--
-- Como aplicar: Supabase, SQL Editor, colar o arquivo inteiro e executar. Pode ser executado mais de uma vez.
-- Nenhum dado é apagado. Enquanto não for aplicado, a escolha funciona normalmente para o próprio jogador,
-- e os heróis dos outros aparecem no Ranking e nos duelos com a versão menino.

BEGIN;

-- A função ganha uma coluna no retorno, e o Postgres só aceita isso recriando a função.
DROP FUNCTION IF EXISTS public.get_global_leaderboard_v2(integer);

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

REVOKE ALL ON ROUTINE public.get_global_leaderboard_v2(p_limit integer) FROM PUBLIC, anon, authenticated, service_role;
GRANT EXECUTE ON ROUTINE public.get_global_leaderboard_v2(p_limit integer) TO anon;
GRANT EXECUTE ON ROUTINE public.get_global_leaderboard_v2(p_limit integer) TO authenticated;
GRANT EXECUTE ON ROUTINE public.get_global_leaderboard_v2(p_limit integer) TO service_role;

COMMIT;
