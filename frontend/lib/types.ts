export interface BubblePosition {
  id?: string;
  x: number;
  y: number;
  w: number;
  h: number;
  type: "speech" | "caption" | "sfx";
  text?: string;
  tailX?: number;
  tailY?: number;
}

export interface Character {
  id: string;
  project_id: string;
  name: string;
  role: string;
  age?: string | null;
  personality: string;
  description: string;
  reference_image_url?: string | null;
  created_at: string;
}

export interface Panel {
  id: string;
  chapter_id: string;
  scene_number: number;
  panel_number: number;
  description: string;
  dialogue: string;
  narration: string;
  sfx: string;
  image_url?: string | null;
  composited_url?: string | null;
  bubble_positions: BubblePosition[];
  character_ids: string[];
  style: string;
  status: string;
  created_at: string;
}

export interface Chapter {
  id: string;
  project_id: string;
  chapter_number: number;
  title: string;
  created_at: string;
  panels: Panel[];
}

export interface Page {
  id: string;
  project_id: string;
  page_number: number;
  layout: "3x2-grid" | "2x2-grid" | "2x3-grid" | "freeform" | "full-bleed" | string;
  panel_ids: string[];
  layout_config: Record<string, unknown>;
  image_url?: string | null;
  created_at: string;
}

export interface Cover {
  id: string;
  project_id: string;
  title: string;
  subtitle: string;
  issue_label: string;
  credits: string;
  image_url?: string | null;
  composited_url?: string | null;
  created_at: string;
}

export interface ProjectSummary {
  id: string;
  user_id?: string | null;
  title: string;
  genre: string;
  style: string;
  story_prompt: string;
  status: string;
  tone?: string | null;
  created_at: string;
  updated_at: string;
  cover?: Cover | null;
  panel_count: number;
  character_count: number;
}

export interface ProjectDetail {
  id: string;
  user_id?: string | null;
  title: string;
  genre: string;
  style: string;
  story_prompt: string;
  status: string;
  tone?: string | null;
  created_at: string;
  updated_at: string;
  characters: Character[];
  chapters: Chapter[];
  pages: Page[];
  cover?: Cover | null;
}
