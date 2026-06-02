import tempfile
import unittest
from pathlib import Path

from autoreelgen.contracts import MediaMetadata
from autoreelgen.providers import ProviderRegistry, SidecarTranscriptionProvider, WholeClipSceneProvider


class ProviderTests(unittest.TestCase):
    def test_fallback_providers_are_swappable_by_capability(self):
        registry = ProviderRegistry()
        self.assertTrue(hasattr(registry.transcription("sidecar"), "transcribe"))
        self.assertTrue(hasattr(registry.scenes("whole-clip"), "detect"))

    def test_sidecar_provider_builds_timestamped_segments(self):
        with tempfile.TemporaryDirectory() as temp:
            audio = Path(temp) / "voice.wav"
            audio.write_bytes(b"not-needed")
            audio.with_suffix(".txt").write_text("Primera frase. Segunda frase.", encoding="utf-8")
            segments = SidecarTranscriptionProvider().transcribe(audio, 4, "es")
            self.assertEqual([(segment.start_sec, segment.end_sec) for segment in segments], [(0, 2), (2, 4)])

    def test_whole_clip_provider_returns_a_valid_scene(self):
        scenes = WholeClipSceneProvider().detect(Path("gym-training.mp4"), MediaMetadata(duration_sec=3))
        self.assertEqual((scenes[0].start_sec, scenes[0].end_sec), (0, 3))


if __name__ == "__main__":
    unittest.main()
