import tempfile
import unittest
import wave
from datetime import datetime, timezone
from pathlib import Path

from autoreelgen.contracts import MediaConfig, ProjectConfig, ProjectInfo
from autoreelgen.exporters import export_fcpxml, export_json, export_resolve
from autoreelgen.service import AutoReelService
from autoreelgen.storage import Storage


class ServiceTests(unittest.TestCase):
    def test_minimal_project_runs_from_input_to_editable_exports(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            raw = root / "brutos"
            raw.mkdir()
            (raw / "pesas-esfuerzo.mp4").write_bytes(b"synthetic-video")
            audio = root / "voice.wav"
            with wave.open(str(audio), "wb") as target:
                target.setnchannels(1)
                target.setsampwidth(2)
                target.setframerate(8000)
                target.writeframes(b"\0\0" * 16000)
            audio.with_suffix(".txt").write_text("La disciplina exige esfuerzo. Repite las pesas.", encoding="utf-8")

            service = AutoReelService(Storage(root / ".data"))
            config = ProjectConfig(
                project=ProjectInfo(name="Test", root_path=str(root), created_at=datetime.now(timezone.utc)),
                media=MediaConfig(raw_video_folder=str(raw), main_audio_file=str(audio)),
            )
            project_id = service.storage.save_project(config)
            job_id = service.storage.create_job(project_id)
            service._run_analysis(project_id, job_id)
            job = service.storage.get_job(job_id)
            self.assertEqual(job["status"], "completed")
            plan = service.load_plan(project_id)
            self.assertEqual(len(plan.video_edits), 2)
            self.assertTrue(plan.video_edits[0].thumbnail)
            cached_job_id = service.storage.create_job(project_id)
            service._run_analysis(project_id, cached_job_id)
            cached_job = service.storage.get_job(cached_job_id)
            self.assertTrue(any("reutilizado desde cache" in warning for warning in cached_job["result"]["warnings"]))
            self.assertTrue(Path(export_json(plan, root / "exports").output_file).exists())
            self.assertTrue(Path(export_fcpxml(plan, root / "exports").output_file).exists())
            self.assertEqual(export_resolve(plan, root / "exports").status, "failed")


if __name__ == "__main__":
    unittest.main()
