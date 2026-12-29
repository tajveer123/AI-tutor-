import uuid
from pathlib import Path

from dotenv import load_dotenv
load_dotenv()

from fastapi import BackgroundTasks, FastAPI, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

from pipeline import make_video

app = FastAPI()
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:3000"],
                   allow_methods=["*"], allow_headers=["*"])

DATA = Path(__file__).parent / "data"
jobs: dict[str, dict] = {}  # in memory: cleared when the server restarts

def run_job(job_id: str, source: Path) -> None:
    job = jobs[job_id]
    try:
        make_video(source, source.parent, lambda msg: job.update(message=msg))
        job.update(status="done", message="Your video is ready")
    except Exception as error:
        job.update(status="error", message=str(error))

@app.post("/jobs")
def create_job(file: UploadFile, tasks: BackgroundTasks):
    suffix = Path(file.filename or "").suffix.lower()
    if suffix not in {".pdf", ".pptx", ".docx"}:
        raise HTTPException(400, "Upload a PDF, PPTX or DOCX file.")
    content = file.file.read(20_000_001)
    if len(content) > 20_000_000:
        raise HTTPException(400, "File is larger than 20 MB.")
    job_id = uuid.uuid4().hex
    folder = DATA / job_id
    folder.mkdir(parents=True)
    source = folder / f"input{suffix}"
    source.write_bytes(content)
    jobs[job_id] = {"status": "working", "message": "Starting"}
    tasks.add_task(run_job, job_id, source)
    return {"id": job_id}

@app.get("/jobs/{job_id}")
def get_job(job_id: str):
    if job_id not in jobs:
        raise HTTPException(404, "Job not found. Upload the file again.")
    return jobs[job_id]

@app.get("/jobs/{job_id}/video")
def get_video(job_id: str):
    if jobs.get(job_id, {}).get("status") != "done":
        raise HTTPException(404, "Video not ready.")
    return FileResponse(DATA / job_id / "lecture.mp4", media_type="video/mp4")
