-- ============================================
-- ComicForge Database Schema (Supabase / PostgreSQL)
-- Run this in Supabase SQL Editor
-- ============================================

CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- Projects
CREATE TABLE IF NOT EXISTS projects (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES auth.users(id) ON DELETE SET NULL,
    title TEXT NOT NULL,
    genre TEXT DEFAULT 'adventure',        -- adventure, sci-fi, mystery, education, fantasy
    style TEXT DEFAULT 'graphic-novel',    -- cartoon, anime, graphic-novel
    story_prompt TEXT,                     -- original user input
    status TEXT DEFAULT 'draft',           -- draft, generating, complete, failed
    tone TEXT,
    created_at TIMESTAMPTZ DEFAULT now(),
    updated_at TIMESTAMPTZ DEFAULT now()
);

-- Characters
CREATE TABLE IF NOT EXISTS characters (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id UUID NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    role TEXT DEFAULT 'supporting',        -- protagonist, antagonist, supporting
    age TEXT,
    personality TEXT,
    description TEXT,                      -- visual DNA (used in every panel prompt)
    reference_image_url TEXT,              -- Supabase Storage URL
    created_at TIMESTAMPTZ DEFAULT now()
);

-- Chapters
CREATE TABLE IF NOT EXISTS chapters (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id UUID NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    chapter_number INT NOT NULL DEFAULT 1,
    title TEXT NOT NULL,
    created_at TIMESTAMPTZ DEFAULT now()
);

-- Panels
CREATE TABLE IF NOT EXISTS panels (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    chapter_id UUID NOT NULL REFERENCES chapters(id) ON DELETE CASCADE,
    scene_number INT DEFAULT 1,
    panel_number INT NOT NULL DEFAULT 1,
    description TEXT,                      -- visual scene description
    dialogue TEXT,                         -- speech bubble text
    narration TEXT,                        -- caption box text
    sfx TEXT,                              -- sound effect text
    image_url TEXT,                        -- Supabase Storage URL (raw generated image)
    composited_url TEXT,                   -- Optional composited panel URL
    bubble_positions JSONB DEFAULT '[]'::jsonb, -- [{id, x, y, w, h, type, text, tailX, tailY}]
    character_ids UUID[] DEFAULT '{}',     -- which characters appear
    style TEXT,                            -- cartoon, anime, graphic-novel
    status TEXT DEFAULT 'pending',         -- pending, generating, complete, failed
    created_at TIMESTAMPTZ DEFAULT now()
);

-- Pages (layout grouping)
CREATE TABLE IF NOT EXISTS pages (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id UUID NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    page_number INT NOT NULL DEFAULT 1,
    layout TEXT DEFAULT '2x2-grid',        -- "3x2-grid", "2x2-grid", "2x3-grid", "freeform", "full-bleed"
    panel_ids UUID[] DEFAULT '{}',         -- ordered list of panel UUIDs
    layout_config JSONB DEFAULT '{}'::jsonb,
    image_url TEXT,                        -- composed page PNG URL
    created_at TIMESTAMPTZ DEFAULT now()
);

-- Cover
CREATE TABLE IF NOT EXISTS covers (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id UUID UNIQUE NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    title TEXT,
    subtitle TEXT,
    issue_label TEXT DEFAULT 'ISSUE #1',
    credits TEXT,
    image_url TEXT,
    composited_url TEXT,
    created_at TIMESTAMPTZ DEFAULT now()
);

-- Daily rate limit tracking (Cloudflare Workers AI 10k neurons/day)
CREATE TABLE IF NOT EXISTS api_usage (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    provider TEXT NOT NULL,                -- cloudflare, ai_horde, gemini, groq
    usage_date DATE NOT NULL DEFAULT CURRENT_DATE,
    count INT NOT NULL DEFAULT 0,
    UNIQUE(provider, usage_date)
);

-- Indexes
CREATE INDEX IF NOT EXISTS idx_projects_user_id ON projects(user_id);
CREATE INDEX IF NOT EXISTS idx_characters_project_id ON characters(project_id);
CREATE INDEX IF NOT EXISTS idx_chapters_project_id ON chapters(project_id);
CREATE INDEX IF NOT EXISTS idx_panels_chapter_id ON panels(chapter_id);
CREATE INDEX IF NOT EXISTS idx_pages_project_id ON pages(project_id);
CREATE INDEX IF NOT EXISTS idx_api_usage_lookup ON api_usage(provider, usage_date);

-- ============================================
-- Row Level Security (RLS)
-- ============================================
ALTER TABLE projects ENABLE ROW LEVEL SECURITY;
ALTER TABLE characters ENABLE ROW LEVEL SECURITY;
ALTER TABLE chapters ENABLE ROW LEVEL SECURITY;
ALTER TABLE panels ENABLE ROW LEVEL SECURITY;
ALTER TABLE pages ENABLE ROW LEVEL SECURITY;
ALTER TABLE covers ENABLE ROW LEVEL SECURITY;

-- Projects policies
CREATE POLICY "Users can view own projects"
    ON projects FOR SELECT
    USING (auth.uid() = user_id);

CREATE POLICY "Users can insert own projects"
    ON projects FOR INSERT
    WITH CHECK (auth.uid() = user_id);

CREATE POLICY "Users can update own projects"
    ON projects FOR UPDATE
    USING (auth.uid() = user_id);

CREATE POLICY "Users can delete own projects"
    ON projects FOR DELETE
    USING (auth.uid() = user_id);

-- Characters policies
CREATE POLICY "Users can manage own characters"
    ON characters FOR ALL
    USING (EXISTS (SELECT 1 FROM projects p WHERE p.id = project_id AND p.user_id = auth.uid()));

-- Chapters policies
CREATE POLICY "Users can manage own chapters"
    ON chapters FOR ALL
    USING (EXISTS (SELECT 1 FROM projects p WHERE p.id = project_id AND p.user_id = auth.uid()));

-- Panels policies
CREATE POLICY "Users can manage own panels"
    ON panels FOR ALL
    USING (EXISTS (
        SELECT 1 FROM chapters c
        JOIN projects p ON p.id = c.project_id
        WHERE c.id = chapter_id AND p.user_id = auth.uid()
    ));

-- Pages policies
CREATE POLICY "Users can manage own pages"
    ON pages FOR ALL
    USING (EXISTS (SELECT 1 FROM projects p WHERE p.id = project_id AND p.user_id = auth.uid()));

-- Covers policies
CREATE POLICY "Users can manage own covers"
    ON covers FOR ALL
    USING (EXISTS (SELECT 1 FROM projects p WHERE p.id = project_id AND p.user_id = auth.uid()));
