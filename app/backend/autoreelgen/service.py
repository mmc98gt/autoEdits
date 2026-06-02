from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from .analysis import analyze_audio, analyze_video
from .contracts import EditDecisionPlan, ProjectConfig
from .exporters import export_fcpxml, export_json, export_resolve
from .ingest import file_hash, scan_video_folder
from .planner import build_plan
from .providers import ProviderRegistry
from .storage import Storage


class AutoReelService:
    def __init__(self, storage: Storage | None = None) -> None:
        self.storage = storage or Storage()
        self.registry = ProviderRegistry()
        self.executor = ThreadPoolExecutor(max_workers=2, thread_name_prefix="autoreelgen")

    def start_analysis(self, project_id: str) -> str:
        job_id = self.storage.create_job(project_id)
        self.executor.submit(self._run_analysis, project_id, job_id)
        return job_id

    def _run_analysis(self, project_id: str, job_id: str) -> None:
        try:
            config = self.storage.load_project(project_id)
            path_errors = config.validate_media_paths()
            if path_errors:
                raise ValueError(" ".join(path_errors))
            self.storage.update_job(job_id, status="running", progress=0.1, message="Escaneando medios")
            videos, scan_errors = scan_video_folder(config.media.raw_video_folder)
            if not videos:
                raise ValueError("No se encontraron videos soportados en la carpeta de brutos.")
            self.storage.update_job(job_id, status="running", progress=0.3, message="Analizando audio")
            audio = analyze_audio(Path(config.media.main_audio_file), self.registry)
            self.storage.save_artifact(project_id, "audio-analysis.json", audio)
            visual = []
            for index, video in enumerate(videos, 1):
                self.storage.update_job(
                    job_id,
                    status="running",
                    progress=0.3 + (0.45 * index / len(videos)),
                    message=f"Analizando video {index}/{len(videos)}: {video.name}",
                )
                try:
                    digest = file_hash(video)
                    analysis = self.storage.load_visual_cache(digest)
                    if analysis is None:
                        asset_dir = self.storage.cache_dir / "visual-assets" / digest.removeprefix("sha256:")
                        analysis = analyze_video(
                            video,
                            self.registry,
                            digest=digest,
                            thumbnail_dir=asset_dir,
                            thumbnail_url_prefix=f"/cache/visual-assets/{digest.removeprefix('sha256:')}",
                        )
                        self.storage.save_visual_cache(analysis)
                    else:
                        scan_errors.append(f"{video.name}: analisis visual reutilizado desde cache.")
                    visual.append(analysis)
                    self.storage.save_artifact(project_id, f"visual-{index:03}.json", analysis)
                except Exception as error:  # Keep processing other media.
                    scan_errors.append(f"{video.name}: {error}")
            if not visual:
                raise ValueError("Ningun video se pudo analizar.")
            self.storage.update_job(job_id, status="running", progress=0.85, message="Generando plan")
            plan = build_plan(config, audio, visual)
            plan_file = self.storage.save_artifact(project_id, "edit-decision-plan.json", plan)
            self.storage.update_job(
                job_id,
                status="completed",
                progress=1,
                message="Plan generado",
                result={"plan_file": str(plan_file), "plan": plan.model_dump(mode="json"), "warnings": scan_errors},
            )
        except Exception as error:
            self.storage.update_job(job_id, status="failed", progress=1, message=str(error))

    def load_plan(self, project_id: str) -> EditDecisionPlan:
        path = self.storage.project_artifacts(project_id) / "edit-decision-plan.json"
        if not path.exists():
            raise KeyError("El proyecto todavia no tiene plan.")
        return EditDecisionPlan.model_validate_json(path.read_text(encoding="utf-8"))

    def export(self, project_id: str, target: str) -> dict:
        plan = self.load_plan(project_id)
        output_dir = Path(self.storage.load_project(project_id).project.root_path) / "exports"
        exporters = {"json": export_json, "fcpxml": export_fcpxml, "resolve": export_resolve}
        if target not in exporters:
            raise ValueError(f"Destino no soportado: {target}")
        result = exporters[target](plan, output_dir)
        return result.model_dump(mode="json")
