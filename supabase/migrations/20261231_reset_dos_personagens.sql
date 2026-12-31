-- RESET DE TODOS OS PERSONAGENS. Rode uma única vez, com o site novo já publicado e depois de 20261231_paragon.sql.
--
-- Zera: nível, XP, Ouro, itens, mochila, gemas, materiais, Armário (as peças), zonas, Torre, bestiário, conquistas,
--       Constelações, Fragmentos Astrais, Renascimentos, liga e ELO, contratos e sequência diária.
-- Fica: a conta, e em cada herói o nome, a classe, a aparência, os baús do Passe ainda fechados e as missões do Passe.
-- Não toca em account_entitlements (Cristais, Fundador, VIP, Passe, auras, espaços extras, elixires, martelos e baús
-- guardados), pagamentos, cupons nem Chefe Mundial.
--
-- Antes de mudar qualquer coisa, copia os heróis inteiros para public.characters_antes_do_reset. A cópia guarda dados
-- de jogadores: apague a tabela quando ela não for mais necessária.

BEGIN;

LOCK TABLE public.characters IN ACCESS EXCLUSIVE MODE;

DO $do$
BEGIN
  IF public.save_era() <> 1 THEN RAISE EXCEPTION 'O reset já foi feito. Nada foi alterado.'; END IF;
END
$do$;

CREATE TABLE public.characters_antes_do_reset AS SELECT * FROM public.characters;
ALTER TABLE public.characters_antes_do_reset ADD PRIMARY KEY (id);
ALTER TABLE public.characters_antes_do_reset ADD FOREIGN KEY (user_id) REFERENCES auth.users(id) ON DELETE CASCADE;
ALTER TABLE public.characters_antes_do_reset ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON TABLE public.characters_antes_do_reset FROM PUBLIC, anon, authenticated, service_role;

-- updated_at fica como está: a vida do Chefe Mundial depende de quantas contas jogaram nos últimos 7 dias.
ALTER TABLE public.characters DISABLE TRIGGER trg_characters_updated_at;

-- O save guarda só quem é o herói. Ao entrar, o jogo vê a era antiga e cria o resto do nível 1 (SaveManager.restart).
UPDATE public.characters SET
  level = 1, elo = 150, power = 100, max_tower_floor = 0, rebirths = 0, paragon = 0,
  difficulty = 'normal', weapon_rarity = 'uncommon', armor_rarity = 'common',
  save_data = jsonb_strip_nulls(jsonb_build_object(
    'charId', slot_id, 'name', name, 'classId', class_id, 'look', save_data->'look',
    'heldChests', save_data->'heldChests', 'seasonTrack', save_data->'seasonTrack',
    'settings', jsonb_build_object('sound', save_data#>'{settings,sound}')));

ALTER TABLE public.characters ENABLE TRIGGER trg_characters_updated_at;

-- A partir daqui, o servidor recusa saves de antes do reset, venham de uma página aberta ou do navegador.
CREATE OR REPLACE FUNCTION public.save_era() RETURNS integer LANGUAGE sql STABLE SET search_path TO '' AS 'SELECT 2';

COMMIT;

-- Conferência: herois e copiados iguais, nivel_maximo 1, era 2.
SELECT (SELECT COUNT(*) FROM public.characters) AS herois,
       (SELECT COUNT(*) FROM public.characters_antes_do_reset) AS copiados,
       (SELECT MAX(level) FROM public.characters) AS nivel_maximo,
       public.save_era() AS era;
