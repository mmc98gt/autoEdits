from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Protocol

from .contracts import AudioSegment, MediaMetadata, VisualScene


class TranscriptionProvider(Protocol):
    name: str

    def transcribe(self, audio_file: Path, duration_sec: float, language: str) -> list[AudioSegment]: ...


class SceneDetectionProvider(Protocol):
    name: str

    def detect(self, video_file: Path, metadata: MediaMetadata) -> list[VisualScene]: ...


def _keywords(text: str) -> list[str]:
    words = re.findall(r"[a-záéíóúüñ0-9]+", text.lower())
    ignored = {"para", "como", "cuando", "esta", "este", "esto", "desde", "sobre", "porque", "pero", "que", "con", "una", "uno", "del", "las", "los", "por"}
    return list(dict.fromkeys(word for word in words if len(word) > 3 and word not in ignored))[:8]


class SidecarTranscriptionProvider:
    name = "sidecar-local"

    def transcribe(self, audio_file: Path, duration_sec: float, language: str) -> list[AudioSegment]:
        json_sidecar = audio_file.with_suffix(".transcript.json")
        text_sidecar = audio_file.with_suffix(".txt")
        if json_sidecar.exists():
            items = json.loads(json_sidecar.read_text(encoding="utf-8"))
            return [
                AudioSegment(
                    id=item.get("id", f"seg_{index:03}"),
                    start_sec=item["start_sec"],
                    end_sec=item["end_sec"],
                    text=item["text"],
                    keywords=item.get("keywords") or _keywords(item["text"]),
                    visual_intent=item.get("visual_intent", item["text"]),
                )
                for index, item in enumerate(items, 1)
            ]
        if text_sidecar.exists():
            sentences = [part.strip() for part in re.split(r"(?<=[.!?])\s+|\n+", text_sidecar.read_text(encoding="utf-8")) if part.strip()]
        else:
            sentences = [f"Audio principal {audio_file.stem.replace('_', ' ')}"]
        segment_duration = duration_sec / len(sentences)
        return [
            AudioSegment(
                id=f"seg_{index:03}",
                start_sec=(index - 1) * segment_duration,
                end_sec=min(index * segment_duration, duration_sec),
                text=sentence,
                keywords=_keywords(sentence),
                visual_intent=sentence,
            )
            for index, sentence in enumerate(sentences, 1)
        ]


class FasterWhisperTranscriptionProvider:
    name = "faster-whisper-local"

    def __init__(self, model: str = "tiny") -> None:
        from faster_whisper import WhisperModel

        self._model = WhisperModel(model, device="cpu", compute_type="int8")

    def transcribe(self, audio_file: Path, duration_sec: float, language: str) -> list[AudioSegment]:
        segments, _ = self._model.transcribe(str(audio_file), language=language)
        return [
            AudioSegment(
                id=f"seg_{index:03}",
                start_sec=segment.start,
                end_sec=segment.end,
                text=segment.text.strip(),
                keywords=_keywords(segment.text),
                visual_intent=segment.text.strip(),
            )
            for index, segment in enumerate(segments, 1)
        ]


class WholeClipSceneProvider:
    name = "whole-clip-local"

    def detect(self, video_file: Path, metadata: MediaMetadata) -> list[VisualScene]:
        stem_words = _keywords(video_file.stem.replace("_", " ").replace("-", " "))
        return [
            VisualScene(
                scene_id=f"{video_file.stem}_s001",
                start_sec=0,
                end_sec=metadata.duration_sec,
                caption=f"Plano detectado en {video_file.stem}",
                tags=stem_words,
            )
        ]


class SceneDetectProvider:
    name = "pyscenedetect-local"

    def detect(self, video_file: Path, metadata: MediaMetadata) -> list[VisualScene]:
        from scenedetect import ContentDetector, detect

        scenes = detect(str(video_file), ContentDetector())
        if not scenes:
            return WholeClipSceneProvider().detect(video_file, metadata)
        return [
            VisualScene(
                scene_id=f"{video_file.stem}_s{index:03}",
                start_sec=start.get_seconds(),
                end_sec=end.get_seconds(),
                caption=f"Escena {index} detectada en {video_file.stem}",
                tags=_keywords(video_file.stem.replace("_", " ").replace("-", " ")),
            )
            for index, (start, end) in enumerate(scenes, 1)
        ]


class ProviderRegistry:
    def transcription(self, preferred: str = "auto") -> TranscriptionProvider:
        if preferred in {"auto", "faster-whisper"}:
            try:
                return FasterWhisperTranscriptionProvider()
            except ImportError:
                if preferred == "faster-whisper":
                    raise RuntimeError("faster-whisper no esta instalado")
        return SidecarTranscriptionProvider()

    def scenes(self, preferred: str = "auto") -> SceneDetectionProvider:
        if preferred in {"auto", "pyscenedetect"}:
            try:
                import scenedetect  # noqa: F401

                return SceneDetectProvider()
            except ImportError:
                if preferred == "pyscenedetect":
                    raise RuntimeError("PySceneDetect no esta instalado")
        return WholeClipSceneProvider()

    def describe(self) -> list[dict]:
        providers = [
            {"capability": "transcription", "provider": "sidecar-local", "available": True},
            {"capability": "scene_detection", "provider": "whole-clip-local", "available": True},
        ]
        try:
            import faster_whisper  # noqa: F401

            whisper = True
        except ImportError:
            whisper = False
        try:
            import scenedetect  # noqa: F401

            scenes = True
        except ImportError:
            scenes = False
        providers.extend([
            {"capability": "transcription", "provider": "faster-whisper-local", "available": whisper},
            {"capability": "scene_detection", "provider": "pyscenedetect-local", "available": scenes},
        ])
        return providers
