"use client";
import { useState } from "react";

const API = "http://localhost:8000";

export default function Home() {
  const [file, setFile] = useState<File | null>(null);
  const [message, setMessage] = useState("");
  const [video, setVideo] = useState("");
  const [busy, setBusy] = useState(false);

  async function generate() {
    if (!file) return;
    setBusy(true);
    setVideo("");
    setMessage("Uploading");
    try {
      const body = new FormData();
      body.append("file", file);
      const res = await fetch(`${API}/jobs`, { method: "POST", body });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail);

      while (true) {
        await new Promise((r) => setTimeout(r, 1500));
        const check = await fetch(`${API}/jobs/${data.id}`);
        const job = await check.json();
        if (!check.ok) throw new Error(job.detail);
        setMessage(job.message);
        if (job.status === "error") break;
        if (job.status === "done") {
          setVideo(`${API}/jobs/${data.id}/video`);
          break;
        }
      }
    } catch (e) {
      const text = e instanceof Error ? e.message : "Something went wrong";
      setMessage(text === "Failed to fetch" ? "Can’t reach the backend. Is it running on port 8000?" : text);
    } finally {
      setBusy(false);
    }
  }

  return (
    <main>
      <h1>AI Teacher</h1>
      <p>Upload your lecture and get a narrated video.</p>
      <div className="screen">
        {video ? <video src={video} controls /> : <span>{message || "Your video will play here"}</span>}
      </div>
      <input type="file" accept=".pdf,.pptx,.docx" onChange={(e) => setFile(e.target.files?.[0] ?? null)} />
      <button onClick={generate} disabled={!file || busy}>
        {busy ? "Making video…" : "Make video"}
      </button>
    </main>
  );
}
