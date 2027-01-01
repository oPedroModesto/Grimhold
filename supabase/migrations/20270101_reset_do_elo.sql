-- RESET DO ELO: todos os heróis voltam a 150. Rode depois de publicar o site com ELO_ERA = 2 em index.html.
--
-- Muda só o ELO, na coluna elo e dentro do save. Nível, itens, Ouro, vitórias, compras e recompensas de liga já
-- recebidas ficam iguais. O ELO anterior fica guardado em public.elo_antes_do_reset, com uma linha por herói: apague
-- a tabela quando não for mais necessária.
-- Como aplicar: Supabase, SQL Editor, colar o arquivo inteiro e executar. Pode ser executado mais de uma vez: quem já
-- está na era nova não é alterado.

BEGIN;

LOCK TABLE public.characters IN ACCESS EXCLUSIVE MODE;

-- Páginas abertas desde antes do reset ainda mandam o ELO antigo: o servidor grava 150 no lugar.
-- Par de ELO_ERA em index.html: mude os dois juntos.
CREATE OR REPLACE FUNCTION public.enforce_elo_era()
 RETURNS trigger
 LANGUAGE plpgsql
 SET search_path TO ''
AS $function$
DECLARE
  v_era JSONB := NEW.save_data#>'{ranking,era}';
BEGIN
  IF (CASE WHEN jsonb_typeof(v_era) = 'number' THEN (v_era#>>'{}')::numeric ELSE 1 END) < 2 THEN
    NEW.elo := 150;
    IF jsonb_typeof(NEW.save_data->'ranking') = 'object' THEN
      NEW.save_data := jsonb_set(NEW.save_data, '{ranking,elo}', '150'::jsonb);
    END IF;
  END IF;
  RETURN NEW;
END;
$function$
;
REVOKE ALL ON ROUTINE public.enforce_elo_era() FROM PUBLIC, anon, authenticated, service_role;

DROP TRIGGER IF EXISTS trg_characters_elo_era ON public.characters;
CREATE TRIGGER trg_characters_elo_era BEFORE INSERT OR UPDATE ON public.characters FOR EACH ROW EXECUTE FUNCTION public.enforce_elo_era();

CREATE TABLE IF NOT EXISTS public.elo_antes_do_reset (
  character_id uuid PRIMARY KEY REFERENCES public.characters(id) ON DELETE CASCADE,
  elo integer NOT NULL,
  guardado_em timestamptz NOT NULL DEFAULT now()
);
ALTER TABLE public.elo_antes_do_reset ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON TABLE public.elo_antes_do_reset FROM PUBLIC, anon, authenticated, service_role;

-- updated_at fica como está: a vida do Chefe Mundial depende de quantas contas jogaram nos últimos 7 dias.
-- O anticheat para durante o reset porque recusa heróis que ainda não entraram desde o reset dos personagens.
ALTER TABLE public.characters DISABLE TRIGGER trg_characters_updated_at;
ALTER TABLE public.characters DISABLE TRIGGER trg_characters_anticheat;

WITH antigos AS (
  SELECT c.id, c.elo FROM public.characters c
  WHERE CASE WHEN jsonb_typeof(c.save_data#>'{ranking,era}') = 'number' THEN (c.save_data#>>'{ranking,era}')::numeric ELSE 1 END < 2
), guardados AS (
  INSERT INTO public.elo_antes_do_reset (character_id, elo) SELECT id, elo FROM antigos
  ON CONFLICT (character_id) DO NOTHING
)
UPDATE public.characters c SET
  elo = 150,
  -- Herói sem "ranking" no save ainda não entrou desde o reset dos personagens: o jogo cria o resto ao entrar
  save_data = CASE WHEN jsonb_typeof(c.save_data->'ranking') = 'object'
    THEN jsonb_set(c.save_data, '{ranking}', (c.save_data->'ranking') || '{"elo": 150, "era": 2}'::jsonb)
    ELSE c.save_data END
FROM antigos a WHERE c.id = a.id;

ALTER TABLE public.characters ENABLE TRIGGER trg_characters_updated_at;
ALTER TABLE public.characters ENABLE TRIGGER trg_characters_anticheat;

COMMIT;

-- Conferência: logo depois de rodar, acima_de_150 deve ser 0 ou contar só quem já pontuou com a regra nova.
SELECT COUNT(*) AS herois,
       COUNT(*) FILTER (WHERE elo > 150) AS acima_de_150,
       MAX(elo) AS maior_elo,
       (SELECT COUNT(*) FROM public.elo_antes_do_reset) AS guardados,
       (SELECT MAX(elo) FROM public.elo_antes_do_reset) AS maior_elo_antes
FROM public.characters;
