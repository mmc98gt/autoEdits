from __future__ import annotations

from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from .contracts import ProjectConfig
from .service import AutoReelService


class ExportRequest(BaseModel):
    target: str


class DialogRequest(BaseModel):
    kind: Literal["directory", "audio"]


def _open_dialog(kind: str) -> str:
    try:
        from tkinter import Tk, filedialog

        window = Tk()
        window.withdraw()
        window.attributes("-topmost", True)
        if kind == "directory":
            selected = filedialog.askdirectory(title="Selecciona una carpeta")
        else:
            selected = filedialog.askopenfilename(
                title="Selecciona el audio principal",
                filetypes=[("Audio", "*.wav *.mp3 *.m4a *.aac *.flac *.ogg *.webm"), ("Todos", "*.*")],
            )
        window.destroy()
        return selected
    except Exception as error:
        raise RuntimeError("No se pudo abrir el selector nativo. Introduce la ruta manualmente.") from error


def create_app(service: AutoReelService | None = None) -> FastAPI:
    service = service or AutoReelService()
    app = FastAPI(title="AutoReelGen", version="0.1.0")
    static_dir = Path(__file__).parent / "static"
    app.mount("/static", StaticFiles(directory=static_dir), name="static")
    app.mount("/cache", StaticFiles(directory=service.storage.cache_dir), name="cache")

    @app.get("/")
    def index() -> FileResponse:
        return FileResponse(static_dir / "index.html")

    @app.get("/api/health")
    def health() -> dict:
        return {"status": "ok", "providers": service.registry.describe()}

    @app.get("/api/projects")
    def projects() -> list[dict]:
        return service.storage.list_projects()

    @app.post("/api/dialog")
    def dialog(request: DialogRequest) -> dict:
        try:
            return {"path": _open_dialog(request.kind)}
        except RuntimeError as error:
            raise HTTPException(status_code=503, detail=str(error)) from error

    @app.post("/api/projects")
    def create_project(config: ProjectConfig) -> dict:
        return {"id": service.storage.save_project(config)}

    @app.get("/api/projects/{project_id}")
    def get_project(project_id: str) -> dict:
        try:
            return service.storage.load_project(project_id).model_dump(mode="json")
        except KeyError as error:
            raise HTTPException(status_code=404, detail=str(error)) from error

    @app.put("/api/projects/{project_id}")
    def update_project(project_id: str, config: ProjectConfig) -> dict:
        return {"id": service.storage.save_project(config, project_id)}

    @app.post("/api/projects/{project_id}/analyze")
    def analyze(project_id: str) -> dict:
        try:
            service.storage.load_project(project_id)
            return {"job_id": service.start_analysis(project_id)}
        except KeyError as error:
            raise HTTPException(status_code=404, detail=str(error)) from error

    @app.get("/api/jobs/{job_id}")
    def get_job(job_id: str) -> dict:
        try:
            return service.storage.get_job(job_id)
        except KeyError as error:
            raise HTTPException(status_code=404, detail=str(error)) from error

    @app.get("/api/projects/{project_id}/plan")
    def get_plan(project_id: str) -> dict:
        try:
            return service.load_plan(project_id).model_dump(mode="json")
        except KeyError as error:
            raise HTTPException(status_code=404, detail=str(error)) from error

    @app.post("/api/projects/{project_id}/export")
    def export(project_id: str, request: ExportRequest) -> dict:
        try:
            return service.export(project_id, request.target)
        except KeyError as error:
            raise HTTPException(status_code=404, detail=str(error)) from error
        except ValueError as error:
            raise HTTPException(status_code=400, detail=str(error)) from error

    return app
