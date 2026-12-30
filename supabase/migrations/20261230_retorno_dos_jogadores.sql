-- Retorno dos jogadores: quantos jogam por dia, quantos voltam depois de 1, 7 e 30 dias, e quantos chegam a pagar.
--
-- Como aplicar: Supabase, SQL Editor, colar o arquivo inteiro e executar. Pode ser executado mais de uma vez.
-- Nenhum dado é apagado. Enquanto não for aplicado, o jogo funciona normalmente e só não registra as visitas.
--
-- Para ver os números: SELECT * FROM public.player_report();

BEGIN;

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

COMMIT;
