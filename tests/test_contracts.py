import unittest

from autoreelgen.contracts import AudioAnalysis, AudioSegment, ModeConfig, seconds_to_frames
from pydantic import ValidationError


class ContractTests(unittest.TestCase):
    def test_seconds_to_frames_is_stable(self):
        self.assertEqual(seconds_to_frames(1.5, 30), 45)
        self.assertEqual(seconds_to_frames(1 / 30, 30), 1)

    def test_audio_segment_must_fit_analysis_duration(self):
        with self.assertRaises(ValidationError):
            AudioAnalysis(
                audio_file="voice.wav",
                duration_sec=2,
                segments=[AudioSegment(id="seg", start_sec=0, end_sec=3, text="hola")],
            )

    def test_local_only_blocks_cloud_policy(self):
        with self.assertRaises(ValidationError):
            ModeConfig(provider_policy="cloud", privacy="local_only")


if __name__ == "__main__":
    unittest.main()
