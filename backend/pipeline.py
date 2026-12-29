"""File -> page images -> narration -> voice -> MP4."""
import asyncio, base64, os, shutil, subprocess
from pathlib import Path

import edge_tts
import pymupdf as fitz
import imageio_ffmpeg

FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
MAX_PAGES = int(os.getenv("MAX_PAGES", "10"))  # keeps test runs quick and cheap

def to_pdf(path: Path) -> Path:
    if path.suffix.lower() == ".pdf":
        return path
    office = shutil.which("soffice") or shutil.which("libreoffice")
    if not office:
        raise RuntimeError("Install LibreOffice for Word/PowerPoint files, or upload a PDF.")
    subprocess.run([office, "--headless", "--convert-to", "pdf", "--outdir",
                    str(path.parent), str(path)], check=True, capture_output=True)
    return path.with_suffix(".pdf")

def write_script(text: str, png: Path) -> str:
    """Use Claude if a key is set, otherwise read the slide text."""
    if not os.getenv("ANTHROPIC_API_KEY"):
        return text.strip() or "This slide has no readable text."
    from anthropic import Anthropic
    image = base64.b64encode(png.read_bytes()).decode()
    reply = Anthropic().messages.create(
        model=os.getenv("CLAUDE_MODEL", "claude-haiku-5-5"),
        max_tokens=1000,
        messages=[{"role": "user", "content": [
            {"type": "image", "source": {"type": "base64", "media_type": "image/png", "data": image}},
            {"type": "text", "text": "You are a friendly teacher. Explain this lecture slide aloud in "
             "under 100 words. Teach the idea, don't just read the bullets. Plain spoken text only."},
        ]}],
    )
    return "".join(b.text for b in reply.content if b.type == "text")

def speak(text: str, out: Path) -> None:
    voice = os.getenv("VOICE", "en-US-AriaNeural")
    asyncio.run(edge_tts.Communicate(text, voice).save(str(out)))

def ffmpeg(*args: str) -> None:
    result = subprocess.run([FFMPEG, "-y", *args], capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(result.stderr[-500:])

def make_video(source: Path, work: Path, progress=lambda msg: None) -> Path:
    progress("Reading your file")
    doc = fitz.open(to_pdf(source))
    total = min(len(doc), MAX_PAGES)
    clips = []
    for i in range(total):
        progress(f"Making slide {i + 1} of {total}")
        page = doc[i]
        png, mp3, mp4 = (work / f"{i}.{ext}" for ext in ("png", "mp3", "mp4"))
        zoom = min(1280 / page.rect.width, 720 / page.rect.height)
        page.get_pixmap(matrix=fitz.Matrix(zoom, zoom)).save(png)
        speak(write_script(page.get_text(), png), mp3)
        ffmpeg("-loop", "1", "-framerate", "25", "-i", str(png), "-i", str(mp3),
               "-vf", "scale=1280:720:force_original_aspect_ratio=decrease,"
                      "pad=1280:720:(ow-iw)/2:(oh-ih)/2:white,format=yuv420p",
               "-c:v", "libx264", "-tune", "stillimage", "-c:a", "aac",
               "-ar", "44100", "-ac", "2", "-shortest", str(mp4))
        clips.append(mp4)

    progress("Joining the slides")
    listing = work / "clips.txt"
    listing.write_text("".join(f"file '{c.name}'\n" for c in clips))
    final = work / "lecture.mp4"
    ffmpeg("-f", "concat", "-safe", "0", "-i", str(listing), "-c", "copy", str(final))
    return final
