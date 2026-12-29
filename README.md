# AI Teacher (rough version)
Upload a PDF, get a narrated video. Needs Python 3.10+, Node 20+ and internet (for the voice).

## 1. Backend (terminal 1)
    cd backend
    python -m venv .venv
    source .venv/bin/activate        # Windows: .venv\Scripts\activate
    pip install -r requirements.txt
    cp .env.example .env             # Windows: copy .env.example .env
    uvicorn main:app --reload --port 8000

## 2. Frontend (terminal 2)
    cd frontend
    npm install
    npm run dev

Open http://localhost:3000 and try a short PDF.

## Notes
- Add ANTHROPIC_API_KEY to backend/.env for real explanations (paid API). Without it, slides are read aloud.
- PPTX/DOCX also need LibreOffice installed.
- The voice uses edge-tts, a free unofficial Microsoft voice service: fine for testing, swap it before a public launch.
- Only the first 10 pages are processed (MAX_PAGES).

## Next
Captions, a database for jobs, a proper job queue (Celery + Redis), deployment.
