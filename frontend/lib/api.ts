import { supabase } from "./supabase";
import type {
  BubblePosition,
  Character,
  Cover,
  Page,
  Panel,
  ProjectDetail,
  ProjectSummary,
} from "./types";

export const API_URL =
  process.env.NEXT_PUBLIC_API_URL?.replace(/\/$/, "") || "http://localhost:8000";

async function getAuthHeader(): Promise<Record<string, string>> {
  if (!supabase) return {};
  try {
    const { data } = await supabase.auth.getSession();
    const token = data.session?.access_token;
    return token ? { Authorization: `Bearer ${token}` } : {};
  } catch {
    return {};
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const authHeader = await getAuthHeader();
  const res = await fetch(`${API_URL}${path}`, {
    ...init,
    headers: {
      ...(init?.body instanceof FormData ? {} : { "Content-Type": "application/json" }),
      ...authHeader,
      ...(init?.headers || {}),
    },
    cache: "no-store",
  });
  if (!res.ok) {
    const errText = await res.text().catch(() => "Request failed");
    throw new Error(errText || `HTTP ${res.status}`);
  }
  return res.json() as Promise<T>;
}

export const api = {
  // Projects
  listProjects: () => request<ProjectSummary[]>("/projects"),
  getProject: (id: string) => request<ProjectDetail>(`/projects/${id}`),
  createProject: (body: {
    title?: string;
    story_prompt: string;
    genre: string;
    style: string;
  }) =>
    request<ProjectDetail>("/projects", {
      method: "POST",
      body: JSON.stringify(body),
    }),
  updateProject: (id: string, body: Partial<ProjectDetail>) =>
    request<ProjectDetail>(`/projects/${id}`, {
      method: "PUT",
      body: JSON.stringify(body),
    }),
  deleteProject: (id: string) =>
    request<{ deleted: boolean; id: string }>(`/projects/${id}`, {
      method: "DELETE",
    }),
  generateProject: (id: string) =>
    request<{ status: string; project_id: string }>(`/projects/${id}/generate`, {
      method: "POST",
    }),

  // Story
  generateStory: (projectId: string) =>
    request<ProjectDetail>(`/projects/${projectId}/story`, { method: "POST" }),
  reviseStory: (projectId: string, feedback: string) =>
    request<ProjectDetail>(`/projects/${projectId}/story/revise`, {
      method: "POST",
      body: JSON.stringify({ feedback }),
    }),

  // Characters
  updateCharacter: (id: string, body: Partial<Character>) =>
    request<Character>(`/characters/${id}`, {
      method: "PUT",
      body: JSON.stringify(body),
    }),
  generateCharacterReference: (id: string) =>
    request<Character>(`/characters/${id}/reference`, { method: "POST" }),
  uploadCharacterReference: (id: string, file: File) => {
    const form = new FormData();
    form.append("file", file);
    return request<Character>(`/characters/${id}/reference/upload`, {
      method: "POST",
      body: form,
    });
  },

  // Panels
  generateAllPanels: (projectId: string) =>
    request<{ project_id: string; count: number }>(`/projects/${projectId}/panels/generate-all`, {
      method: "POST",
    }),
  regeneratePanel: (panelId: string) =>
    request<Panel>(`/panels/${panelId}/regenerate`, { method: "POST" }),
  updatePanel: (panelId: string, body: Partial<Panel>) =>
    request<Panel>(`/panels/${panelId}`, {
      method: "PUT",
      body: JSON.stringify(body),
    }),
  updatePanelBubbles: (panelId: string, bubble_positions: BubblePosition[]) =>
    request<Panel>(`/panels/${panelId}/bubbles`, {
      method: "PUT",
      body: JSON.stringify({ bubble_positions }),
    }),

  // Pages
  createPage: (
    projectId: string,
    body: { page_number?: number; layout: string; panel_ids: string[] }
  ) =>
    request<Page>(`/projects/${projectId}/pages`, {
      method: "POST",
      body: JSON.stringify(body),
    }),
  updatePage: (pageId: string, body: Partial<Page>) =>
    request<Page>(`/pages/${pageId}`, {
      method: "PUT",
      body: JSON.stringify(body),
    }),
  composePage: (pageId: string) =>
    request<Page>(`/pages/${pageId}/compose`, { method: "POST" }),
  deletePage: (pageId: string) =>
    request<{ deleted: boolean }>(`/pages/${pageId}`, { method: "DELETE" }),

  // Cover
  generateCover: (projectId: string) =>
    request<Cover>(`/projects/${projectId}/cover/generate`, { method: "POST" }),
  updateCover: (projectId: string, body: Partial<Cover>) =>
    request<Cover>(`/projects/${projectId}/cover`, {
      method: "PUT",
      body: JSON.stringify(body),
    }),

  // Export
  exportProject: (projectId: string, format: "pdf" | "png") =>
    request<{
      format: string;
      project_id: string;
      page_count: number;
      download_url?: string;
      urls?: string[];
      size_bytes?: number;
    }>(`/projects/${projectId}/export`, {
      method: "POST",
      body: JSON.stringify({ format }),
    }),

  // Voice transcription (Groq Whisper fallback)
  transcribeVoice: (file: File) => {
    const form = new FormData();
    form.append("file", file);
    return request<{ text: string }>("/voice/transcribe", {
      method: "POST",
      body: form,
    });
  },

  // 5-Step Wizard endpoints
  runStepStory: (projectId: string, regenerate = false) =>
    request<{ status: string; provider?: string; data: Record<string, unknown> }>(
      `/projects/${projectId}/steps/story${regenerate ? "/regenerate" : ""}`,
      { method: "POST" }
    ),
  runStepCharacters: (projectId: string, regenerate = false) =>
    request<{ status: string; data: { characters: Character[] } }>(
      `/projects/${projectId}/steps/characters${regenerate ? "/regenerate" : ""}`,
      { method: "POST" }
    ),
  runStepPanels: (projectId: string) =>
    request<{ status: string; data: { panels: Array<Record<string, unknown>> } }>(
      `/projects/${projectId}/steps/panels`,
      { method: "POST" }
    ),
  runStepLayout: (projectId: string, layout: string) =>
    request<{ status: string; data: { pages: Page[] } }>(
      `/projects/${projectId}/steps/layout`,
      { method: "POST", body: JSON.stringify({ layout }) }
    ),
  runStepCover: (projectId: string, regenerate = false) =>
    request<{ status: string; data: Cover & { cover_url?: string } }>(
      `/projects/${projectId}/steps/cover${regenerate ? "/regenerate" : ""}`,
      { method: "POST" }
    ),
};
