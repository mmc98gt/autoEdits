from __future__ import annotations

import hashlib
import html
import json
import shutil
import subprocess
import wave
from pathlib import Path

from .contracts import MediaMetadata

VIDEO_EXTENSIONS = {".mp4", ".mov", ".mkv", ".avi", ".webm", ".m4v"}
AUDIO_EXTENSIONS = {".wav", ".mp3", ".m4a", ".aac", ".flac", ".ogg", ".webm"}


def scan_video_folder(folder: str) -> tuple[list[Path], list[str]]:
    root = Path(folder)
    if not root.is_dir():
        return [], [f"No existe la carpeta de brutos: {folder}"]
    files = sorted(path for path in root.rglob("*") if path.is_file() and path.suffix.lower() in VIDEO_EXTENSIONS)
    return files, []


def file_hash(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    return f"sha256:{digest.hexdigest()}"


def _ffprobe(path: Path) -> dict | None:
    if not shutil.which("ffprobe"):
        return None
    command = [
        "ffprobe", "-v", "error", "-show_entries",
        "format=duration:stream=codec_type,width,height,avg_frame_rate",
        "-of", "json", str(path),
    ]
    try:
        return json.loads(subprocess.check_output(command, text=True, stderr=subprocess.STDOUT, timeout=20))
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired, json.JSONDecodeError):
        return None


def media_metadata(path: Path, *, default_duration: float = 5.0) -> MediaMetadata:
    probe = _ffprobe(path)
    if probe:
        duration = float(probe.get("format", {}).get("duration") or default_duration)
        video = next((stream for stream in probe.get("streams", []) if stream.get("codec_type") == "video"), {})
        rate = video.get("avg_frame_rate", "30/1")
        numerator, _, denominator = rate.partition("/")
        fps = float(numerator) / float(denominator or 1)
        resolution = f"{video.get('width')}x{video.get('height')}" if video.get("width") else "unknown"
        return MediaMetadata(duration_sec=duration, fps=fps or 30, resolution=resolution)
    if path.suffix.lower() == ".wav":
        try:
            with wave.open(str(path), "rb") as audio:
                return MediaMetadata(duration_sec=audio.getnframes() / audio.getframerate(), fps=30, resolution="audio")
        except wave.Error:
            pass
    return MediaMetadata(duration_sec=default_duration, fps=30, resolution="unknown")


def generate_thumbnail(video_file: Path, scene_id: str, at_sec: float, output_dir: Path, public_prefix: str) -> str:
    output_dir.mkdir(parents=True, exist_ok=True)
    safe_id = "".join(character if character.isalnum() or character in "-_" else "_" for character in scene_id)
    if shutil.which("ffmpeg"):
        output_file = output_dir / f"{safe_id}.jpg"
        command = ["ffmpeg", "-y", "-ss", str(at_sec), "-i", str(video_file), "-frames:v", "1", "-vf", "scale=480:-1", str(output_file)]
        try:
            subprocess.check_output(command, stderr=subprocess.STDOUT, timeout=30)
            return f"{public_prefix}/{output_file.name}"
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
            pass
    output_file = output_dir / f"{safe_id}.svg"
    label = html.escape(video_file.stem)
    output_file.write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" width="480" height="270"><rect width="100%" height="100%" fill="#14212a"/><text x="24" y="138" fill="#79d2b0" font-family="Arial" font-size="22">{label}</text></svg>',
        encoding="utf-8",
    )
    return f"{public_prefix}/{output_file.name}"
