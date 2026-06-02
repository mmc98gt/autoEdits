from __future__ import annotations

from pathlib import Path

from .contracts import AudioAnalysis, VisualAnalysis
from .ingest import file_hash, generate_thumbnail, media_metadata
from .providers import ProviderRegistry


def analyze_audio(audio_file: Path, registry: ProviderRegistry, language: str = "es") -> AudioAnalysis:
    metadata = media_metadata(audio_file, default_duration=30)
    provider = registry.transcription()
    segments = provider.transcribe(audio_file, metadata.duration_sec, language)
    return AudioAnalysis(
        audio_file=str(audio_file),
        duration_sec=metadata.duration_sec,
        language=language,
        provider=provider.name,
        segments=segments,
    )


def analyze_video(
    video_file: Path,
    registry: ProviderRegistry,
    *,
    digest: str | None = None,
    thumbnail_dir: Path | None = None,
    thumbnail_url_prefix: str = "",
) -> VisualAnalysis:
    metadata = media_metadata(video_file)
    provider = registry.scenes()
    scenes = provider.detect(video_file, metadata)
    if thumbnail_dir:
        for scene in scenes:
            scene.assets.thumbnail = generate_thumbnail(
                video_file,
                scene.scene_id,
                (scene.start_sec + scene.end_sec) / 2,
                thumbnail_dir,
                thumbnail_url_prefix,
            )
    return VisualAnalysis(
        source_file=str(video_file),
        file_hash=digest or file_hash(video_file),
        provider=provider.name,
        metadata=metadata,
        scenes=scenes,
    )
