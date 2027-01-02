-- Na mesma liga, a diferença de força deixa de reduzir os pontos de ELO.
-- Como aplicar: depois de 20270102_ranking_e_missoes_no_servidor.sql, colar no SQL Editor do Supabase, executar e publicar o site.
-- Só troca a função de cálculo: não muda o ELO de ninguém.

-- Pontos por vencer. Par de RankingSystem.duelReward e BALANCE.ELO_* em index.html: mude os dois juntos.
-- Liga menor não vale nada. Na mesma liga a força não conta. De liga maior, a força reduz, mas nunca abaixo de um rival de mesmo ELO.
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
  v_points NUMERIC := LEAST(120, 30 + (p_rival_elo - p_my_elo) / 10.0);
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

-- CREATE OR REPLACE mantém as permissões; repetido aqui por segurança.
REVOKE ALL ON ROUTINE public.pvp_win_gain(integer, integer, integer, integer, integer) FROM PUBLIC, anon, authenticated, service_role;

-- Conferência: 30 (mesmo ELO, rival 10 vezes mais fraco), 0 (liga menor), 30 (liga maior, rival fraco), 15 (segunda vitória do dia).
SELECT public.pvp_win_gain(150, 5000, 150, 500, 0) AS mesma_liga, public.pvp_win_gain(950, 500, 850, 500, 0) AS liga_menor,
  public.pvp_win_gain(390, 5000, 410, 500, 0) AS liga_maior, public.pvp_win_gain(150, 5000, 150, 500, 1) AS segunda_vitoria;
