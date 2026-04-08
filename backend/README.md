# Memory Revival Platform - Backend

## Environment Variables
# Copy .env.example to .env and fill in your values

## Setup
```bash
python -m venv venv
source venv/bin/activate  # or venv\Scripts\activate on Windows
pip install -r requirements.txt
```

## Run
```bash
uvicorn app.main:app --reload --port 8000
```

## Run Celery Worker
```bash
celery -A app.workers.celery_app worker --loglevel=info
```

On Windows, prefer:

```bash
celery -A app.workers.celery_app worker --pool=solo --loglevel=info
```

## Nano Banana / Veo

To enable Google image polishing and image-to-video:

```bash
GEMINI_API_KEY=your_key_here
IMAGE_POLISHER_PROVIDER=auto
IMAGE_TO_VIDEO_PROVIDER=auto
NANOBANANA_IMAGE_MODEL=gemini-2.5-flash-image
VEO_VIDEO_MODEL=veo-3.1-generate-preview
```

With `auto`, the backend uses Google when `GEMINI_API_KEY` is present and falls back to the local Pillow/OpenCV pipeline otherwise.
