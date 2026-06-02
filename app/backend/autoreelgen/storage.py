from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator
from uuid import uuid4

from .contracts import AudioAnalysis, EditDecisionPlan, ProjectConfig, VisualAnalysis


class Storage:
    def __init__(self, data_dir: Path | None = None) -> None:
        self.data_dir = data_dir or Path.home() / ".autoreelgen"
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.cache_dir = self.data_dir / "cache"
        self.cache_dir.mkdir(exist_ok=True)
        self.db_path = self.data_dir / "autoreelgen.sqlite3"
        self._init_db()

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        connection = sqlite3.connect(self.db_path)
        connection.row_factory = sqlite3.Row
        try:
            yield connection
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    def _init_db(self) -> None:
        with self._connect() as db:
            db.executescript(
                """
                CREATE TABLE IF NOT EXISTS projects (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    config_json TEXT NOT NULL,
                    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                );
                CREATE TABLE IF NOT EXISTS jobs (
                    id TEXT PRIMARY KEY,
                    project_id TEXT NOT NULL,
                    status TEXT NOT NULL,
                    progress REAL NOT NULL DEFAULT 0,
                    message TEXT NOT NULL DEFAULT '',
                    result_json TEXT,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                );
                """
            )

    def save_project(self, config: ProjectConfig, project_id: str | None = None) -> str:
        project_id = project_id or uuid4().hex
        payload = config.model_dump_json()
        with self._connect() as db:
            db.execute(
                """
                INSERT INTO projects(id, name, config_json) VALUES (?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    name=excluded.name,
                    config_json=excluded.config_json,
                    updated_at=CURRENT_TIMESTAMP
                """,
                (project_id, config.project.name, payload),
            )
        return project_id

    def list_projects(self) -> list[dict]:
        with self._connect() as db:
            rows = db.execute("SELECT id, name, updated_at FROM projects ORDER BY updated_at DESC").fetchall()
        return [dict(row) for row in rows]

    def load_project(self, project_id: str) -> ProjectConfig:
        with self._connect() as db:
            row = db.execute("SELECT config_json FROM projects WHERE id = ?", (project_id,)).fetchone()
        if not row:
            raise KeyError(f"project not found: {project_id}")
        return ProjectConfig.model_validate_json(row["config_json"])

    def create_job(self, project_id: str) -> str:
        job_id = uuid4().hex
        with self._connect() as db:
            db.execute("INSERT INTO jobs(id, project_id, status) VALUES (?, ?, 'queued')", (job_id, project_id))
        return job_id

    def update_job(self, job_id: str, *, status: str, progress: float, message: str, result: dict | None = None) -> None:
        with self._connect() as db:
            db.execute(
                """
                UPDATE jobs SET status=?, progress=?, message=?, result_json=?, updated_at=CURRENT_TIMESTAMP
                WHERE id=?
                """,
                (status, progress, message, json.dumps(result) if result else None, job_id),
            )

    def get_job(self, job_id: str) -> dict:
        with self._connect() as db:
            row = db.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone()
        if not row:
            raise KeyError(f"job not found: {job_id}")
        result = dict(row)
        result["result"] = json.loads(result.pop("result_json")) if result["result_json"] else None
        return result

    def project_artifacts(self, project_id: str) -> Path:
        path = self.cache_dir / project_id
        path.mkdir(exist_ok=True)
        return path

    def save_artifact(self, project_id: str, filename: str, model: ProjectConfig | AudioAnalysis | VisualAnalysis | EditDecisionPlan) -> Path:
        path = self.project_artifacts(project_id) / filename
        path.write_text(model.model_dump_json(indent=2), encoding="utf-8")
        return path

    def load_visual_cache(self, digest: str) -> VisualAnalysis | None:
        path = self.cache_dir / "visual" / f"{digest.removeprefix('sha256:')}.json"
        if not path.exists():
            return None
        return VisualAnalysis.model_validate_json(path.read_text(encoding="utf-8"))

    def save_visual_cache(self, analysis: VisualAnalysis) -> Path:
        path = self.cache_dir / "visual" / f"{analysis.file_hash.removeprefix('sha256:')}.json"
        path.parent.mkdir(exist_ok=True)
        path.write_text(analysis.model_dump_json(indent=2), encoding="utf-8")
        return path
