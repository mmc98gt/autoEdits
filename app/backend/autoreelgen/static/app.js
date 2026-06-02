const byId = (id) => document.getElementById(id);
let currentProjectId = "";
let pollTimer = null;

async function request(url, options = {}) {
  const response = await fetch(url, { headers: { "Content-Type": "application/json" }, ...options });
  const body = await response.json();
  if (!response.ok) throw new Error(body.detail || "Error inesperado");
  return body;
}

function config() {
  const root = byId("rootPath").value.trim();
  return {
    project: { name: byId("name").value.trim(), root_path: root },
    media: { raw_video_folder: byId("videoFolder").value.trim(), main_audio_file: byId("audioFile").value.trim() },
    timeline: { fps: Number(byId("fps").value), resolution: byId("resolution").value, duration_mode: "audio", platform_preset: "reels" },
    mode: { provider_policy: byId("providerPolicy").value, privacy: "local_only" },
    style: { pacing: byId("pacing").value, min_shot_duration: 0.8, max_shot_duration: 3, avoid_repeated_clip: true }
  };
}

function applyConfig(value) {
  byId("name").value = value.project.name;
  byId("rootPath").value = value.project.root_path;
  byId("videoFolder").value = value.media.raw_video_folder;
  byId("audioFile").value = value.media.main_audio_file;
  byId("fps").value = value.timeline.fps;
  byId("resolution").value = value.timeline.resolution;
  byId("pacing").value = value.style.pacing;
  byId("providerPolicy").value = value.mode.provider_policy;
}

async function loadProjects() {
  const projects = await request("/api/projects");
  byId("projects").innerHTML = `<option value="">Nuevo proyecto</option>${projects.map(p => `<option value="${p.id}">${p.name}</option>`).join("")}`;
  if (!currentProjectId && projects.length) {
    currentProjectId = projects[0].id;
    byId("projects").value = currentProjectId;
    applyConfig(await request(`/api/projects/${currentProjectId}`));
  }
}

async function saveProject() {
  const method = currentProjectId ? "PUT" : "POST";
  const url = currentProjectId ? `/api/projects/${currentProjectId}` : "/api/projects";
  const result = await request(url, { method, body: JSON.stringify(config()) });
  currentProjectId = result.id;
  byId("projectMessage").textContent = "Proyecto guardado.";
  await loadProjects();
  byId("projects").value = currentProjectId;
}

async function analyze() {
  try {
    await saveProject();
    const { job_id } = await request(`/api/projects/${currentProjectId}/analyze`, { method: "POST" });
    if (pollTimer) clearInterval(pollTimer);
    pollTimer = setInterval(() => poll(job_id), 600);
    poll(job_id);
  } catch (error) {
    byId("jobMessage").textContent = error.message;
    byId("jobMessage").className = "message error";
  }
}

async function poll(jobId) {
  const job = await request(`/api/jobs/${jobId}`);
  byId("progressBar").style.width = `${job.progress * 100}%`;
  byId("jobMessage").textContent = job.message;
  if (job.status === "completed" || job.status === "failed") {
    clearInterval(pollTimer);
    if (job.status === "completed") renderPlan(job.result.plan);
    else byId("jobMessage").className = "message error";
  }
}

function renderPlan(plan) {
  byId("planEmpty").hidden = true;
  byId("plan").innerHTML = plan.video_edits.map(edit => `
    <article class="decision">
      <strong>${edit.segment_id} · ${Math.round(edit.confidence * 100)}% confianza</strong>
      ${edit.thumbnail ? `<img class="thumbnail" src="${edit.thumbnail}" alt="Miniatura ${edit.segment_id}" />` : ""}
      <p>${edit.source_file}</p>
      <p class="meta">Fuente ${edit.source_in_sec.toFixed(2)}s - ${edit.source_out_sec.toFixed(2)}s · Timeline ${edit.record_in_sec.toFixed(2)}s - ${edit.record_out_sec.toFixed(2)}s</p>
      <p>${edit.reason}</p>
      <p class="meta">Alternativas: ${edit.alternatives.map(item => item.scene_id).join(", ") || "ninguna"}</p>
    </article>
  `).join("");
}

async function exportPlan(target) {
  if (!currentProjectId) return alert("Selecciona o crea un proyecto.");
  try {
    const result = await request(`/api/projects/${currentProjectId}/export`, { method: "POST", body: JSON.stringify({ target }) });
    alert(result.status === "success" ? `Exportado: ${result.output_file}` : result.warnings.join("\n"));
  } catch (error) {
    alert(error.message);
  }
}

byId("save").onclick = () => saveProject().catch(error => byId("projectMessage").textContent = error.message);
byId("analyze").onclick = analyze;
byId("projects").onchange = async (event) => {
  currentProjectId = event.target.value;
  if (currentProjectId) applyConfig(await request(`/api/projects/${currentProjectId}`));
};
document.querySelectorAll("[data-export]").forEach(button => button.onclick = () => exportPlan(button.dataset.export));
document.querySelectorAll("[data-dialog]").forEach(button => button.onclick = async () => {
  try {
    const result = await request("/api/dialog", { method: "POST", body: JSON.stringify({ kind: button.dataset.dialog }) });
    if (result.path) byId(button.dataset.target).value = result.path;
  } catch (error) {
    byId("projectMessage").textContent = error.message;
  }
});
request("/api/health").then(() => byId("health").textContent = "Backend local disponible");
loadProjects();
