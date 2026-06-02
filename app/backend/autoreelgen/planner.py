from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from .contracts import (
    AudioAnalysis,
    AudioMain,
    EditAlternative,
    EditDecisionPlan,
    Marker,
    PlanTimeline,
    ProjectConfig,
    VideoEdit,
    VisualAnalysis,
    VisualScene,
)


@dataclass
class Candidate:
    source_file: str
    scene: VisualScene
    score: float


def _tokens(*parts: str) -> set[str]:
    return set(re.findall(r"[a-záéíóúüñ0-9]+", " ".join(parts).lower()))


def _score(query: set[str], scene: VisualScene) -> float:
    scene_tokens = _tokens(scene.caption, *scene.tags)
    semantic = len(query & scene_tokens) / max(len(query), 1)
    technical = (scene.scores.quality + scene.scores.motion + scene.scores.stability) / 3
    return min(1, 0.65 * semantic + 0.35 * technical)


def _trim_scene(scene: VisualScene, requested: float) -> tuple[float, float]:
    duration = min(requested, scene.end_sec - scene.start_sec)
    return scene.start_sec, scene.start_sec + duration


def build_plan(config: ProjectConfig, audio: AudioAnalysis, videos: list[VisualAnalysis]) -> EditDecisionPlan:
    edits: list[VideoEdit] = []
    previous_source: str | None = None
    all_scenes = [(video.source_file, scene) for video in videos for scene in video.scenes]
    for segment in audio.segments:
        query = _tokens(segment.text, segment.visual_intent, *segment.keywords)
        candidates = [
            Candidate(source_file, scene, _score(query, scene))
            for source_file, scene in all_scenes
            if scene.end_sec > scene.start_sec
        ]
        candidates.sort(key=lambda item: item.score, reverse=True)
        if config.style.avoid_repeated_clip and previous_source and any(item.source_file != previous_source for item in candidates):
            candidates.sort(key=lambda item: (item.source_file == previous_source, -item.score))
        if not candidates:
            continue
        chosen = candidates[0]
        segment_duration = segment.end_sec - segment.start_sec
        source_in, source_out = _trim_scene(chosen.scene, segment_duration)
        actual_duration = source_out - source_in
        edits.append(
            VideoEdit(
                segment_id=segment.id,
                scene_id=chosen.scene.scene_id,
                source_file=chosen.source_file,
                source_in_sec=source_in,
                source_out_sec=source_out,
                record_in_sec=segment.start_sec,
                record_out_sec=min(segment.start_sec + actual_duration, audio.duration_sec),
                confidence=round(chosen.score, 4),
                reason=f"Seleccion local: {chosen.scene.caption}; score semantico y tecnico {chosen.score:.2f}.",
                thumbnail=chosen.scene.assets.thumbnail,
                alternatives=[
                    EditAlternative(scene_id=item.scene.scene_id, source_file=item.source_file, score=round(item.score, 4))
                    for item in candidates[1:4]
                ],
            )
        )
        previous_source = chosen.source_file
    return EditDecisionPlan(
        timeline=PlanTimeline(
            name=f"AUTO_REEL_{Path(config.project.root_path).name.upper()}",
            fps=config.timeline.fps,
            resolution=config.timeline.resolution,
            duration_sec=audio.duration_sec,
        ),
        audio_main=AudioMain(file=audio.audio_file),
        video_edits=edits,
        markers=[
            Marker(time_sec=edit.record_in_sec, name=edit.segment_id, note=f"{edit.reason} Confianza: {edit.confidence:.2f}")
            for edit in edits
        ],
    )
