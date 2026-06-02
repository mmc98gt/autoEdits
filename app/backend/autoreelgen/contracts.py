from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field, model_validator

SCHEMA_VERSION = "0.1"


class StrictModel(BaseModel):
    model_config = {"extra": "forbid"}


class ProjectInfo(StrictModel):
    name: str = Field(min_length=1, max_length=120)
    root_path: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class MediaConfig(StrictModel):
    raw_video_folder: str = ""
    main_audio_file: str = ""
    music_file: str | None = None


class TimelineConfig(StrictModel):
    fps: float = Field(default=30, gt=0, le=240)
    resolution: str = Field(default="1080x1920", pattern=r"^\d+x\d+$")
    duration_mode: Literal["audio", "custom"] = "audio"
    platform_preset: Literal["reels", "tiktok", "shorts", "youtube", "custom"] = "reels"


class ModeConfig(StrictModel):
    provider_policy: Literal["local_only", "hybrid", "cloud"] = "local_only"
    privacy: Literal["local_only", "confirm_before_cloud_upload", "cloud_allowed"] = "local_only"

    @model_validator(mode="after")
    def local_only_is_consistent(self) -> "ModeConfig":
        if self.privacy == "local_only" and self.provider_policy == "cloud":
            raise ValueError("cloud provider policy is incompatible with local_only privacy")
        return self


class StyleConfig(StrictModel):
    pacing: Literal["slow", "balanced", "fast"] = "balanced"
    min_shot_duration: float = Field(default=0.8, gt=0)
    max_shot_duration: float = Field(default=3.0, gt=0)
    avoid_repeated_clip: bool = True

    @model_validator(mode="after")
    def duration_range_is_valid(self) -> "StyleConfig":
        if self.min_shot_duration > self.max_shot_duration:
            raise ValueError("min_shot_duration cannot exceed max_shot_duration")
        return self


class ProjectConfig(StrictModel):
    schema_version: str = SCHEMA_VERSION
    project: ProjectInfo
    media: MediaConfig = Field(default_factory=MediaConfig)
    timeline: TimelineConfig = Field(default_factory=TimelineConfig)
    mode: ModeConfig = Field(default_factory=ModeConfig)
    style: StyleConfig = Field(default_factory=StyleConfig)

    def validate_media_paths(self) -> list[str]:
        errors: list[str] = []
        if not self.media.raw_video_folder or not Path(self.media.raw_video_folder).is_dir():
            errors.append("La carpeta de brutos no existe.")
        if not self.media.main_audio_file or not Path(self.media.main_audio_file).is_file():
            errors.append("El audio principal no existe.")
        return errors


class AudioSegment(StrictModel):
    id: str
    start_sec: float = Field(ge=0)
    end_sec: float = Field(gt=0)
    text: str
    keywords: list[str] = Field(default_factory=list)
    visual_intent: str = ""

    @model_validator(mode="after")
    def range_is_valid(self) -> "AudioSegment":
        if self.end_sec <= self.start_sec:
            raise ValueError("audio segment end_sec must be greater than start_sec")
        return self


class AudioAnalysis(StrictModel):
    schema_version: str = SCHEMA_VERSION
    audio_file: str
    duration_sec: float = Field(gt=0)
    language: str = "es"
    provider: str = "fallback"
    segments: list[AudioSegment]
    beats: list[float] = Field(default_factory=list)

    @model_validator(mode="after")
    def segments_fit_duration(self) -> "AudioAnalysis":
        if any(segment.end_sec > self.duration_sec + 0.001 for segment in self.segments):
            raise ValueError("audio segment exceeds audio duration")
        return self


class MediaMetadata(StrictModel):
    duration_sec: float = Field(gt=0)
    fps: float = Field(default=30, gt=0)
    resolution: str = "unknown"


class SceneScores(StrictModel):
    quality: float = Field(default=0.5, ge=0, le=1)
    motion: float = Field(default=0.5, ge=0, le=1)
    face_presence: float = Field(default=0.0, ge=0, le=1)
    stability: float = Field(default=0.5, ge=0, le=1)


class SceneAssets(StrictModel):
    thumbnail: str | None = None
    embedding_id: str | None = None


class VisualScene(StrictModel):
    scene_id: str
    start_sec: float = Field(ge=0)
    end_sec: float = Field(gt=0)
    caption: str = ""
    tags: list[str] = Field(default_factory=list)
    scores: SceneScores = Field(default_factory=SceneScores)
    assets: SceneAssets = Field(default_factory=SceneAssets)

    @model_validator(mode="after")
    def range_is_valid(self) -> "VisualScene":
        if self.end_sec <= self.start_sec:
            raise ValueError("scene end_sec must be greater than start_sec")
        return self


class VisualAnalysis(StrictModel):
    schema_version: str = SCHEMA_VERSION
    source_file: str
    file_hash: str
    provider: str = "fallback"
    metadata: MediaMetadata
    scenes: list[VisualScene]

    @model_validator(mode="after")
    def scenes_fit_duration(self) -> "VisualAnalysis":
        if any(scene.end_sec > self.metadata.duration_sec + 0.001 for scene in self.scenes):
            raise ValueError("scene exceeds media duration")
        return self


class EditAlternative(StrictModel):
    scene_id: str
    source_file: str
    score: float = Field(ge=0, le=1)


class VideoEdit(StrictModel):
    segment_id: str
    scene_id: str
    source_file: str
    source_in_sec: float = Field(ge=0)
    source_out_sec: float = Field(gt=0)
    record_in_sec: float = Field(ge=0)
    record_out_sec: float = Field(gt=0)
    track: int = Field(default=1, ge=1)
    fit: Literal["trim_to_segment", "loop", "hold"] = "trim_to_segment"
    confidence: float = Field(ge=0, le=1)
    reason: str
    thumbnail: str | None = None
    alternatives: list[EditAlternative] = Field(default_factory=list)

    @model_validator(mode="after")
    def ranges_are_valid(self) -> "VideoEdit":
        if self.source_out_sec <= self.source_in_sec:
            raise ValueError("source range must be positive")
        if self.record_out_sec <= self.record_in_sec:
            raise ValueError("record range must be positive")
        return self


class PlanTimeline(StrictModel):
    name: str
    fps: float = Field(gt=0)
    resolution: str
    duration_sec: float = Field(gt=0)


class AudioMain(StrictModel):
    file: str
    track: int = Field(default=1, ge=1)
    record_sec: float = Field(default=0, ge=0)


class Marker(StrictModel):
    time_sec: float = Field(ge=0)
    color: str = "Green"
    name: str
    note: str = ""


class EditDecisionPlan(StrictModel):
    schema_version: str = SCHEMA_VERSION
    timeline: PlanTimeline
    audio_main: AudioMain
    video_edits: list[VideoEdit]
    markers: list[Marker] = Field(default_factory=list)

    @model_validator(mode="after")
    def edits_fit_timeline(self) -> "EditDecisionPlan":
        if any(edit.record_out_sec > self.timeline.duration_sec + 0.001 for edit in self.video_edits):
            raise ValueError("video edit exceeds timeline duration")
        return self


class ExportResult(StrictModel):
    schema_version: str = SCHEMA_VERSION
    target: Literal["json", "fcpxml", "resolve"]
    status: Literal["success", "failed"]
    timeline_name: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    output_file: str | None = None
    warnings: list[str] = Field(default_factory=list)


def seconds_to_frames(seconds: float, fps: float) -> int:
    return round(seconds * fps)
