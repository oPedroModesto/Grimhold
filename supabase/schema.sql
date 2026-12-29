-- =============================================================================
-- GRIMHOLD: CRÔNICAS DA CINZA (2.5D) — SUPABASE SCHEMA (LOGIN + SAVES + RANKING)
-- Projeto: Grimhold (vnnldzmeoajwwslvsupw)
-- Aplicado via migração: create_aethelgard_profiles_characters_and_leaderboard
-- =============================================================================

-- 1. Tabela de Perfis de Conta (vinculada ao Supabase Auth: auth.users)
CREATE TABLE IF NOT EXISTS public.profiles (
  id UUID PRIMARY KEY REFERENCES auth.users(id) ON DELETE CASCADE,
  display_name TEXT NOT NULL DEFAULT 'Aventureiro',
  active_slot_id TEXT,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 2. Tabela de Personagens & Saves (até 6 personagens por conta)
CREATE TABLE IF NOT EXISTS public.characters (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
  slot_id TEXT NOT NULL,
  name TEXT NOT NULL CHECK (char_length(name) BETWEEN 1 AND 24),
  class_id TEXT NOT NULL CHECK (class_id IN ('warrior', 'mage', 'rogue')),
  level INTEGER NOT NULL DEFAULT 1 CHECK (level >= 1 AND level <= 200),
  elo INTEGER NOT NULL DEFAULT 150,
  power INTEGER NOT NULL DEFAULT 100,
  max_tower_floor INTEGER NOT NULL DEFAULT 0,
  rebirths INTEGER NOT NULL DEFAULT 0,
  difficulty TEXT NOT NULL DEFAULT 'normal' CHECK (difficulty IN ('normal', 'nightmare', 'inferno')),
  weapon_rarity TEXT NOT NULL DEFAULT 'common',
  armor_rarity TEXT NOT NULL DEFAULT 'common',
  save_version INTEGER NOT NULL DEFAULT 4,
  save_data JSONB NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  CONSTRAINT characters_user_slot_unique UNIQUE (user_id, slot_id)
);

-- Índices para carregamento rápido da conta e ordenação do Ranking Global
CREATE INDEX IF NOT EXISTS idx_characters_user_id ON public.characters(user_id);
CREATE INDEX IF NOT EXISTS idx_characters_elo_desc ON public.characters(elo DESC, power DESC);
CREATE INDEX IF NOT EXISTS idx_characters_power_desc ON public.characters(power DESC);
CREATE INDEX IF NOT EXISTS idx_characters_tower_desc ON public.characters(max_tower_floor DESC);

-- 3. Trigger para atualizar updated_at automaticamente (search_path imutável)
CREATE OR REPLACE FUNCTION public.set_updated_at()
RETURNS TRIGGER
LANGUAGE plpgsql
SET search_path = ''
AS $$
BEGIN
  NEW.updated_at = NOW();
  RETURN NEW;
END;
$$;

REVOKE ALL ON FUNCTION public.set_updated_at() FROM PUBLIC, anon, authenticated;

DROP TRIGGER IF EXISTS trg_profiles_updated_at ON public.profiles;
CREATE TRIGGER trg_profiles_updated_at
  BEFORE UPDATE ON public.profiles
  FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

DROP TRIGGER IF EXISTS trg_characters_updated_at ON public.characters;
CREATE TRIGGER trg_characters_updated_at
  BEFORE UPDATE ON public.characters
  FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

-- 4. Trigger automático para criar perfil em public.profiles ao cadastrar usuário
CREATE OR REPLACE FUNCTION public.handle_new_user()
RETURNS TRIGGER
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = ''
AS $$
BEGIN
  INSERT INTO public.profiles (id, display_name)
  VALUES (
    NEW.id,
    COALESCE(
      NULLIF(TRIM(NEW.raw_user_meta_data ->> 'display_name'), ''),
      SPLIT_PART(NEW.email, '@', 1),
      'Aventureiro'
    )
  )
  ON CONFLICT (id) DO NOTHING;
  RETURN NEW;
END;
$$;

REVOKE ALL ON FUNCTION public.handle_new_user() FROM PUBLIC, anon, authenticated;

DROP TRIGGER IF EXISTS on_auth_user_created ON auth.users;
CREATE TRIGGER on_auth_user_created
  AFTER INSERT ON auth.users
  FOR EACH ROW EXECUTE FUNCTION public.handle_new_user();

-- 5. Permissões explícitas de Data API + Row Level Security (RLS) com (select auth.uid())
GRANT USAGE ON SCHEMA public TO anon, authenticated;
GRANT SELECT, INSERT, UPDATE ON public.profiles TO authenticated;
GRANT SELECT, INSERT, UPDATE, DELETE ON public.characters TO authenticated;

ALTER TABLE public.profiles ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.characters ENABLE ROW LEVEL SECURITY;

-- Políticas de profiles
DROP POLICY IF EXISTS "profiles_select_own" ON public.profiles;
CREATE POLICY "profiles_select_own"
  ON public.profiles FOR SELECT
  TO authenticated
  USING ((select auth.uid()) = id);

DROP POLICY IF EXISTS "profiles_insert_own" ON public.profiles;
CREATE POLICY "profiles_insert_own"
  ON public.profiles FOR INSERT
  TO authenticated
  WITH CHECK ((select auth.uid()) = id);

DROP POLICY IF EXISTS "profiles_update_own" ON public.profiles;
CREATE POLICY "profiles_update_own"
  ON public.profiles FOR UPDATE
  TO authenticated
  USING ((select auth.uid()) = id)
  WITH CHECK ((select auth.uid()) = id);

-- Políticas de characters (somente o dono lê/grava seu save_data completo)
DROP POLICY IF EXISTS "characters_select_own" ON public.characters;
CREATE POLICY "characters_select_own"
  ON public.characters FOR SELECT
  TO authenticated
  USING ((select auth.uid()) = user_id);

DROP POLICY IF EXISTS "characters_insert_own" ON public.characters;
CREATE POLICY "characters_insert_own"
  ON public.characters FOR INSERT
  TO authenticated
  WITH CHECK ((select auth.uid()) = user_id);

DROP POLICY IF EXISTS "characters_update_own" ON public.characters;
CREATE POLICY "characters_update_own"
  ON public.characters FOR UPDATE
  TO authenticated
  USING ((select auth.uid()) = user_id)
  WITH CHECK ((select auth.uid()) = user_id);

DROP POLICY IF EXISTS "characters_delete_own" ON public.characters;
CREATE POLICY "characters_delete_own"
  ON public.characters FOR DELETE
  TO authenticated
  USING ((select auth.uid()) = user_id);

-- 6. Função RPC segura para o Ranking Global (expõe apenas estatísticas públicas de arena)
CREATE OR REPLACE FUNCTION public.get_global_leaderboard(p_limit INTEGER DEFAULT 50)
RETURNS TABLE (
  id TEXT,
  user_id UUID,
  slot_id TEXT,
  name TEXT,
  guild TEXT,
  class_id TEXT,
  lv INTEGER,
  elo INTEGER,
  power INTEGER,
  tower INTEGER,
  rebirths INTEGER,
  rar TEXT,
  arm_rar TEXT
)
LANGUAGE sql
SECURITY DEFINER
SET search_path = ''
AS $$
  SELECT
    'cloud_' || c.id::TEXT AS id,
    c.user_id,
    c.slot_id,
    c.name,
    COALESCE(NULLIF(p.display_name, ''), 'Nuvem') AS guild,
    c.class_id,
    c.level AS lv,
    c.elo,
    c.power,
    c.max_tower_floor AS tower,
    c.rebirths,
    c.weapon_rarity AS rar,
    c.armor_rarity AS arm_rar
  FROM public.characters c
  LEFT JOIN public.profiles p ON p.id = c.user_id
  ORDER BY c.elo DESC, c.power DESC
  LIMIT LEAST(GREATEST(p_limit, 1), 100);
$$;

REVOKE ALL ON FUNCTION public.get_global_leaderboard(INTEGER) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION public.get_global_leaderboard(INTEGER) TO anon, authenticated;
