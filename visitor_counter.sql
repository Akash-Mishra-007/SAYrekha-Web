
-- =====================================================
-- SAYrekha: Persistent Visitor Counter
-- Database: Supabase PostgreSQL
-- Schema: public
-- =====================================================

-- 1. Create the visitor counter table
CREATE TABLE IF NOT EXISTS public.site_stats (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    visits BIGINT NOT NULL DEFAULT 0
);

-- 2. Initialize the visitor counter
INSERT INTO public.site_stats (id, visits)
VALUES (1, 0)
ON CONFLICT (id) DO NOTHING;

-- 3. Enable Row Level Security
ALTER TABLE public.site_stats ENABLE ROW LEVEL SECURITY;

-- 4. Prevent direct public table access
REVOKE ALL ON TABLE public.site_stats FROM anon, authenticated;

-- 5. Create the atomic increment function
CREATE OR REPLACE FUNCTION public.increment_site_visits()
RETURNS BIGINT
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = ''
AS $$
DECLARE
    new_count BIGINT;
BEGIN
    UPDATE public.site_stats
    SET visits = visits + 1
    WHERE id = 1
    RETURNING visits INTO new_count;

    RETURN new_count;
END;
$$;

-- 6. Allow anonymous users to execute only this function
REVOKE ALL ON FUNCTION public.increment_site_visits() FROM PUBLIC;

GRANT EXECUTE ON FUNCTION public.increment_site_visits() TO anon;

-- =====================================================
-- 7. Verify the visitor counter
-- =====================================================

SELECT * FROM public.site_stats;

-- =====================================================
-- 8. Test increment (run separately when required)
-- =====================================================
-- SELECT public.increment_site_visits();
