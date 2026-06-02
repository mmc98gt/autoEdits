import { FormEvent, useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import "./styles.css";

type ProjectSummary = { id: string; name: string };
type Edit = {
  segment_id: string;
  source_file: string;
  source_in_sec: number;
  source_out_sec: number;
  record_in_sec: number;
  record_out_sec: number;
  confidence: number;
  reason: string;
  thumbnail?: string;
};
type Job = { status: string; progress: number; message: string; result?: { plan: { video_edits: Edit[] } } };

const initial = {
  name: "Mi reel",
  rootPath: "",
  videoFolder: "",
  audioFile: "",
  resolution: "1080x1920",
  fps: 30,
  pacing: "balanced",
  providerPolicy: "local_only",
};

async function api<T>(url: string, options?: RequestInit): Promise<T> {
  const response = await fetch(url, { headers: { "Content-Type": "application/json" }, ...options });
  const body = await response.json();
  if (!response.ok) throw new Error(body.detail ?? "Error inesperado");
  return body;
}

function App() {
  const [form, setForm] = useState(initial);
  const [projects, setProjects] = useState<ProjectSummary[]>([]);
  const [projectId, setProjectId] = useState("");
  const [job, setJob] = useState<Job | null>(null);
  const [edits, setEdits] = useState<Edit[]>([]);
  const [message, setMessage] = useState("");

  useEffect(() => { void api<ProjectSummary[]>("/api/projects").then(setProjects); }, []);

  function payload() {
    return {
      project: { name: form.name, root_path: form.rootPath },
      media: { raw_video_folder: form.videoFolder, main_audio_file: form.audioFile },
      timeline: { fps: form.fps, resolution: form.resolution, duration_mode: "audio", platform_preset: "reels" },
      mode: { provider_policy: form.providerPolicy, privacy: "local_only" },
      style: { pacing: form.pacing, min_shot_duration: 0.8, max_shot_duration: 3, avoid_repeated_clip: true },
    };
  }

  async function save() {
    const result = await api<{ id: string }>(projectId ? `/api/projects/${projectId}` : "/api/projects", {
      method: projectId ? "PUT" : "POST",
      body: JSON.stringify(payload()),
    });
    setProjectId(result.id);
    setMessage("Proyecto guardado.");
    return result.id;
  }

  async function analyze(event: FormEvent) {
    event.preventDefault();
    const id = await save();
    const result = await api<{ job_id: string }>(`/api/projects/${id}/analyze`, { method: "POST" });
    const timer = window.setInterval(async () => {
      const current = await api<Job>(`/api/jobs/${result.job_id}`);
      setJob(current);
      if (current.status === "completed" || current.status === "failed") {
        clearInterval(timer);
        setEdits(current.result?.plan.video_edits ?? []);
      }
    }, 500);
  }

  async function exportPlan(target: string) {
    const result = await api<{ output_file?: string; warnings: string[] }>(`/api/projects/${projectId}/export`, {
      method: "POST", body: JSON.stringify({ target }),
    });
    window.alert(result.output_file ?? result.warnings.join("\n"));
  }

  return (
    <main>
      <header><div><p className="eyebrow">MVP local-first</p><h1>AutoReelGen</h1><p>Analiza medios, revisa decisiones y exporta una timeline editable.</p></div></header>
      <form className="card" onSubmit={analyze}>
        <p className="eyebrow">1. Proyecto</p><h2>Configuracion base</h2>
        <div className="grid">
          {(["name", "rootPath", "videoFolder", "audioFile"] as const).map(key => <label key={key}>{key}<input value={form[key]} onChange={event => setForm({ ...form, [key]: event.target.value })} /></label>)}
          <label>Formato<select value={form.resolution} onChange={event => setForm({ ...form, resolution: event.target.value })}><option>1080x1920</option><option>1920x1080</option></select></label>
          <label>FPS<input type="number" value={form.fps} onChange={event => setForm({ ...form, fps: Number(event.target.value) })} /></label>
        </div>
        <div className="actions"><button type="button" onClick={() => void save()}>Guardar proyecto</button><button className="primary">Analizar y generar propuesta</button></div>
        <p>{message}</p>
      </form>
      <section className="card"><p className="eyebrow">2. Trabajo local</p><h2>Estado del analisis</h2><div className="progress"><div style={{ width: `${(job?.progress ?? 0) * 100}%` }} /></div><p>{job?.message ?? "Todavia no se ha iniciado ningun analisis."}</p></section>
      <section className="card"><p className="eyebrow">3. Preview auditable</p><h2>Decisiones de montaje</h2><div className="actions">{["json", "fcpxml", "resolve"].map(target => <button key={target} onClick={() => void exportPlan(target)}>Exportar {target}</button>)}</div>{edits.map(edit => <article className="decision" key={edit.segment_id}><strong>{edit.segment_id} · {Math.round(edit.confidence * 100)}%</strong>{edit.thumbnail && <img className="thumbnail" src={edit.thumbnail} alt={`Miniatura ${edit.segment_id}`} />}<p>{edit.source_file}</p><p>{edit.reason}</p></article>)}</section>
    </main>
  );
}

createRoot(document.getElementById("root")!).render(<App />);
