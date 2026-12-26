# ComicForge — AI-Powered Comic Creation Platform

Convert any story idea into a complete comic book with **100% free-tier APIs (no credit card required)**.

- **Frontend:** Next.js 14 (App Router, TypeScript), Tailwind CSS, Zustand, React Query
- **Backend:** FastAPI (Python 3.11+), SQLAlchemy 2.0 (async), Pillow, FPDF2, SSE (`sse-starlette`)
- **Database / Auth / Storage:** Supabase Free (with automatic local SQLite + filesystem fallback for zero-setup dev)
- **LLM Story Engine:** Google Gemini 2.5 Flash (primary) → Groq `openai/gpt-oss-120b` (fallback) → Built-in Demo Story Generator
- **Image Generation:** Cloudflare Workers AI `@cf/black-forest-labs/flux-1-schnell` (primary) → AI Horde SDXL (fallback) → Stylized Comic Placeholder Art
- **Optional GPU:** Kaggle 2× T4 notebooks for turnaround sheets & character LoRAs

---

## Project Structure

```text
comic-platform/
├── frontend/               # Next.js 14 App Router UI
│   ├── app/                # Landing, Projects, New, Story, Characters, Panels, Pages, Cover, Export
│   ├── components/         # StoryEditor, CharacterCard, PanelGrid, PanelEditor, PageLayoutEditor, CoverEditor, ExportModal, GenerationProgress
│   ├── lib/                # API client, Supabase client, TypeScript types
│   └── stores/             # Zustand state (useProjectStore, useAuthStore)
├── backend/                # FastAPI async backend
│   ├── models/             # SQLAlchemy ORM models
│   ├── schemas/            # Pydantic request/response schemas
│   ├── routers/            # auth, projects, story, characters, panels, pages, cover, export
│   ├── services/           # llm, image_gen, compositor, pdf_export, storage, usage
│   └── workers/            # Background generation pipeline + SSE event stream
├── supabase/schema.sql     # PostgreSQL schema + indexes + RLS policies
├── kaggle-notebooks/       # Optional SDXL character reference & LoRA notebooks
├── docker-compose.yml      # Local Postgres + Redis + Backend + Frontend
└── .env.example            # Environment variable template
```

---

## Quick Start (Local — Zero Keys Required!)

ComicForge runs out of the box with local SQLite, local static storage, and smart demo story/art fallbacks — add free API keys anytime to unlock live AI generation.

### 1. Backend
```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate  |  macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```
API docs: http://localhost:8000/docs

### 2. Frontend
```bash
cd frontend
npm install
npm run dev
```
App: http://localhost:3000

### Or with Docker Compose
```bash
docker compose up --build
```

---

## Free API Keys Setup (No Credit Card)

Copy `.env.example` to `backend/.env` and fill in any combination:

1. **Supabase** (https://supabase.com) — Run `supabase/schema.sql` in the SQL Editor, create public bucket `comic-images`, copy URL / anon / service keys.
2. **Gemini 2.5 Flash** (https://aistudio.google.com) — Create free API key → `GEMINI_API_KEY`.
3. **Groq Fallback** (https://console.groq.com) — Create free API key → `GROQ_API_KEY`.
4. **Cloudflare Workers AI** (https://dashboard.cloudflare.com) — Workers & Pages → AI → Create Token → `CF_ACCOUNT_ID` & `CF_API_TOKEN`.
5. **AI Horde** (https://aihorde.net) — Works anonymously with `AI_HORDE_API_KEY=0000000000`.

---

## Deployment (Free Tiers)

- **Backend → Railway:** Deploy `backend/` with `pip install -r requirements.txt` and start command `uvicorn main:app --host 0.0.0.0 --port $PORT`.
- **Frontend → Vercel:** Import `frontend/`, set `NEXT_PUBLIC_API_URL` to your Railway backend URL, and deploy.
