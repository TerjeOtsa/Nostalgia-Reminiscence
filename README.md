# Memory Revival Platform

> AI-powered photo restoration and cinematic memory creation.

Upload your old, faded, or damaged photos. The platform restores them using AI, generates cinematic videos, and delivers a polished digital album via a private link.

---

## Architecture Overview

```
┌──────────────────────────────────────────────────────────────────────┐
│                          FRONTEND (Next.js)                         │
│  ┌────────────┐  ┌─────────────────┐  ┌───────────────────────────┐ │
│  │ Upload Page │  │ Processing Page │  │       Album Page          │ │
│  │ (drag&drop) │  │ (step tracker)  │  │ (gallery/video/compare)   │ │
│  └──────┬─────┘  └───────┬─────────┘  └───────────┬───────────────┘ │
└─────────┼────────────────┼─────────────────────────┼────────────────┘
          │                │ poll                     │
          ▼                ▼                          ▼
┌──────────────────────────────────────────────────────────────────────┐
│                        API LAYER (FastAPI)                           │
│  POST /upload   GET /status/{id}   GET /album/{id}   GET /download  │
└─────────┬────────────────────────────────────────────────────────────┘
          │ Celery task
          ▼
┌──────────────────────────────────────────────────────────────────────┐
│                    WORKFLOW ENGINE (LangGraph)                        │
│                                                                      │
│  Intake → Analysis → Restoration → Enhancement → Story               │
│    → Video → QA → Album → Delivery                                   │
│                                                                      │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐  │
│  │ Intake   │ │ Analysis │ │ Restore  │ │ Enhance  │ │ Story    │  │
│  │ Agent    │ │ Agent    │ │ Agent    │ │ Agent    │ │ Agent    │  │
│  └──────────┘ └──────────┘ └──────────┘ └──────────┘ └──────────┘  │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐               │
│  │ Video    │ │ QA       │ │ Album    │ │ Delivery │               │
│  │ Agent    │ │ Agent    │ │ Agent    │ │ Agent    │               │
│  └──────────┘ └──────────┘ └──────────┘ └──────────┘               │
└─────────┬────────────────────────────────────────────────────────────┘
          │ calls
          ▼
┌──────────────────────────────────────────────────────────────────────┐
│                         TOOL LAYER                                   │
│  restore_image() · enhance_image() · upscale_image() · animate()    │
│  generate_video() · create_album() · store_file() · send_delivery() │
└─────────┬───────────────┬──────────────────────┬────────────────────┘
          │               │                      │
          ▼               ▼                      ▼
    ┌──────────┐   ┌──────────┐           ┌──────────┐
    │PostgreSQL│   │  Redis   │           │ S3/MinIO │
    │(metadata)│   │ (queue)  │           │ (files)  │
    └──────────┘   └──────────┘           └──────────┘
```

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Frontend | Next.js 14, TypeScript, TailwindCSS |
| Backend | Python, FastAPI |
| AI Orchestration | LangGraph (multi-agent pipeline) |
| Database | PostgreSQL (via SQLAlchemy async) |
| Queue | Redis + Celery |
| Storage | S3 / MinIO (local dev) |
| Image Processing | Pillow, OpenCV |
| Video Generation | OpenCV (Ken Burns effects) |

## Project Structure

```
backend/
├── app/
│   ├── api/              # FastAPI routes
│   │   └── routes/       # upload, jobs, albums, health
│   ├── agents/           # LangGraph agents (9 agents)
│   ├── tools/            # Processing tools (storage, image, video, album, delivery)
│   ├── workflows/        # LangGraph pipeline definition
│   ├── models/           # SQLAlchemy ORM models
│   ├── schemas/          # Pydantic request/response schemas
│   ├── workers/          # Celery tasks
│   ├── db/               # Database session management
│   ├── config.py         # Environment configuration
│   ├── logging_config.py # Structured logging
│   └── main.py           # FastAPI app entry point

frontend/
├── app/
│   ├── layout.tsx        # Root layout with nav
│   ├── page.tsx          # Home / upload page
│   ├── processing/[jobId]/page.tsx  # Real-time processing tracker
│   └── album/[jobId]/page.tsx       # Album viewer
├── components/
│   ├── upload-zone.tsx       # Drag & drop uploader
│   └── before-after-slider.tsx  # Image comparison slider
└── lib/
    ├── api.ts            # Typed API client
    └── utils.ts          # Utility functions
```

## Quick Start

### 1. Start Infrastructure
```bash
docker-compose up -d
```

### 2. Backend
```bash
cd backend
python -m venv venv
venv\Scripts\activate       # Windows
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload --port 8000
```

### 3. Celery Worker
```bash
cd backend
celery -A app.workers.celery_app worker --loglevel=info
```

### 4. Frontend
```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:3000

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/upload/` | Upload photos, creates a job |
| GET | `/api/v1/jobs/` | List user's jobs |
| GET | `/api/v1/jobs/status/{id}` | Poll job status |
| GET | `/api/v1/jobs/{id}` | Full job details |
| GET | `/api/v1/jobs/{id}/images` | Images for a job |
| GET | `/api/v1/albums/{id}` | Album details |
| GET | `/api/v1/albums/shared/{token}` | Public album link |
| GET | `/api/v1/albums/download/{id}` | Download link |
| GET | `/api/v1/health` | Health check |

## Agent Pipeline

Each agent has a **single responsibility** and calls **tools** instead of doing raw processing:

1. **IntakeAgent** – Validates uploaded images, checks dimensions/format
2. **AnalysisAgent** – Analyzes damage level, detects faces, estimates era
3. **RestorationAgent** – Removes scratches, noise; applies color correction
4. **EnhancementAgent** – Face enhancement, detail boost, color grading
5. **StoryAgent** – Generates captions and narrative flow
6. **VideoAgent** – Creates cinematic Ken Burns videos
7. **QAAgent** – Quality scoring, identity preservation check
8. **AlbumAgent** – Builds album layout structure
9. **DeliveryAgent** – Persists results, sends notification

### Error Handling
- Each agent retries up to 3 times on failure
- Graceful fallbacks (e.g., skip video → slideshow only)
- Partial completion supported (some images may fail)

## Data Model

```sql
Users     (id, email, external_id, stripe_customer_id, created_at)
Jobs      (id, user_id, status, title, total_images, processed_images, ...)
Images    (id, job_id, original_url, restored_url, enhanced_url, analysis, ...)
Albums    (id, job_id, title, share_token, structure JSON, is_published, ...)
```

## Quality Rules (Enforced)

- ✅ No hallucinated faces
- ✅ No unrealistic animation
- ✅ Preserve identity
- ✅ Prefer subtlety over exaggeration
- ✅ Minimum quality score threshold (60%)

## Output Format

Every completed job produces:
```json
{
  "images": [...],
  "videos": [...],
  "album": { "pages": [...], "theme": "classic" },
  "status": "completed"
}
```

## Development Phases

- **Phase 1 (MVP)**: Upload → Restore → Album page ✅
- **Phase 2**: Video generation, story grouping
- **Phase 3**: QA agent, advanced album layouts
