-- Níveis Paragon no lugar do Renascimento, e a "era" dos saves, usada pelo reset dos personagens.
--
-- Como aplicar: Supabase, SQL Editor, colar o arquivo inteiro e executar. Pode ser executado mais de uma vez.
-- Nenhum dado é apagado e nenhum herói é alterado. Rode ANTES de 20261231_reset_dos_personagens.sql.

BEGIN;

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

COMMIT;
