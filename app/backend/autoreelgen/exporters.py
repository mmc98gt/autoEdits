from __future__ import annotations

import importlib
from pathlib import Path
from xml.etree.ElementTree import Element, ElementTree, SubElement

from .contracts import EditDecisionPlan, ExportResult, seconds_to_frames


def export_json(plan: EditDecisionPlan, output_dir: Path) -> ExportResult:
    output_dir.mkdir(parents=True, exist_ok=True)
    output_file = output_dir / f"{plan.timeline.name}.json"
    output_file.write_text(plan.model_dump_json(indent=2), encoding="utf-8")
    return ExportResult(target="json", status="success", timeline_name=plan.timeline.name, output_file=str(output_file))


def export_fcpxml(plan: EditDecisionPlan, output_dir: Path) -> ExportResult:
    output_dir.mkdir(parents=True, exist_ok=True)
    fps = plan.timeline.fps
    root = Element("fcpxml", version="1.10")
    resources = SubElement(root, "resources")
    video_assets: dict[str, str] = {}
    for index, edit in enumerate(plan.video_edits, 1):
        if edit.source_file not in video_assets:
            asset_id = f"r{index}"
            video_assets[edit.source_file] = asset_id
            SubElement(resources, "asset", id=asset_id, name=Path(edit.source_file).name, src=Path(edit.source_file).as_uri())
    audio_id = "audio-main"
    SubElement(resources, "asset", id=audio_id, name=Path(plan.audio_main.file).name, src=Path(plan.audio_main.file).as_uri())
    library = SubElement(root, "library")
    event = SubElement(library, "event", name="AutoReelGen")
    project = SubElement(event, "project", name=plan.timeline.name)
    sequence = SubElement(project, "sequence", duration=f"{seconds_to_frames(plan.timeline.duration_sec, fps)}/{round(fps)}s")
    spine = SubElement(sequence, "spine")
    SubElement(spine, "asset-clip", ref=audio_id, name=Path(plan.audio_main.file).name, offset="0s", start="0s")
    for edit in plan.video_edits:
        clip = SubElement(
            spine,
            "asset-clip",
            ref=video_assets[edit.source_file],
            name=Path(edit.source_file).name,
            offset=f"{seconds_to_frames(edit.record_in_sec, fps)}/{round(fps)}s",
            start=f"{seconds_to_frames(edit.source_in_sec, fps)}/{round(fps)}s",
            duration=f"{seconds_to_frames(edit.record_out_sec - edit.record_in_sec, fps)}/{round(fps)}s",
        )
        SubElement(clip, "note").text = edit.reason
    output_file = output_dir / f"{plan.timeline.name}.fcpxml"
    ElementTree(root).write(output_file, encoding="utf-8", xml_declaration=True)
    return ExportResult(target="fcpxml", status="success", timeline_name=plan.timeline.name, output_file=str(output_file))


def export_resolve(plan: EditDecisionPlan, output_dir: Path) -> ExportResult:
    json_result = export_json(plan, output_dir)
    warnings = [f"Plan JSON guardado en {json_result.output_file}."]
    try:
        importlib.import_module("DaVinciResolveScript")
    except ImportError:
        warnings.append("Resolve API no disponible. Usa el FCPXML o configura el SDK de Resolve.")
        return ExportResult(target="resolve", status="failed", timeline_name=plan.timeline.name, warnings=warnings)
    warnings.append("SDK detectado, pero la escritura directa de timeline queda desactivada en este MVP para evitar cambios destructivos.")
    return ExportResult(target="resolve", status="failed", timeline_name=plan.timeline.name, warnings=warnings)
