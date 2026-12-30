-- Chefe Mundial: um Titã por fim de semana, com uma só barra de vida para todos os jogadores.
-- Abre na sexta às 18:00 e fecha na segunda às 00:00 (horário de Brasília). Cada conta tem 3 ataques por dia.
-- O dano vem em pontos: cerca de 1.000 é um bom ataque para o nível do herói, em qualquer nível.
-- A luta roda no navegador, então o servidor limita os ataques por dia e os pontos de cada um.
-- Rode uma vez no SQL Editor do Supabase. Pode ser rodado de novo sem perder dados.

BEGIN;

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

COMMIT;
