import unittest
from datetime import datetime, timezone

from autoreelgen.contracts import (
    AudioAnalysis,
    AudioSegment,
    MediaMetadata,
    ProjectConfig,
    ProjectInfo,
    VisualAnalysis,
    VisualScene,
)
from autoreelgen.planner import build_plan


class PlannerTests(unittest.TestCase):
    def test_planner_matches_tags_and_avoids_immediate_source_repeat(self):
        config = ProjectConfig(project=ProjectInfo(name="Test", root_path="C:/tmp/test", created_at=datetime.now(timezone.utc)))
        audio = AudioAnalysis(
            audio_file="voice.wav",
            duration_sec=4,
            segments=[
                AudioSegment(id="seg_001", start_sec=0, end_sec=2, text="pesas esfuerzo", keywords=["pesas"]),
                AudioSegment(id="seg_002", start_sec=2, end_sec=4, text="pesas esfuerzo", keywords=["pesas"]),
            ],
        )
        metadata = MediaMetadata(duration_sec=5)
        videos = [
            VisualAnalysis(source_file="gym-a.mp4", file_hash="sha256:a", metadata=metadata, scenes=[VisualScene(scene_id="a", start_sec=0, end_sec=5, tags=["pesas", "esfuerzo"])]),
            VisualAnalysis(source_file="gym-b.mp4", file_hash="sha256:b", metadata=metadata, scenes=[VisualScene(scene_id="b", start_sec=0, end_sec=5, tags=["pesas"])]),
        ]
        plan = build_plan(config, audio, videos)
        self.assertEqual(len(plan.video_edits), 2)
        self.assertNotEqual(plan.video_edits[0].source_file, plan.video_edits[1].source_file)
        self.assertTrue(plan.video_edits[0].reason)


if __name__ == "__main__":
    unittest.main()
