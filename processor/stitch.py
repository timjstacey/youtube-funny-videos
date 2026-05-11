import os
import subprocess


def select_clips(clips: list[dict], target_seconds: int = 600) -> list[dict]:
    selected = []
    total = 0
    for clip in clips:
        selected.append(clip)
        total += clip["duration_seconds"]
        if total >= target_seconds:
            break
    return selected


def build_title_card(text: str, output_path: str, duration: int = 3, resolution: tuple = (1920, 1080)):
    w, h = resolution
    escaped = text.replace("'", "\\'").replace(":", "\\:")
    cmd = [
        "ffmpeg", "-y",
        "-f", "lavfi",
        "-i", f"color=black:size={w}x{h}:rate=30",
        "-vf", f"drawtext=text='{escaped}':fontcolor=white:fontsize=72:x=(w-text_w)/2:y=(h-text_h)/2",
        "-t", str(duration),
        "-c:v", "libx264",
        "-an",
        output_path,
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"ffmpeg title card failed:\n{result.stderr}")


def stitch_clips(
    clips: list[dict],
    output_path: str,
    channel_name: str,
    episode: int,
    work_dir: str,
) -> float:
    os.makedirs(work_dir, exist_ok=True)

    intro_path = os.path.join(work_dir, "intro.mp4")
    outro_path = os.path.join(work_dir, "outro.mp4")

    build_title_card(f"{channel_name}\\nEpisode {episode}", intro_path)
    build_title_card(channel_name, outro_path)

    concat_path = os.path.join(work_dir, "concat.txt")
    entries = [intro_path] + [c["file_path"] for c in clips] + [outro_path]
    with open(concat_path, "w") as f:
        for path in entries:
            f.write(f"file '{os.path.abspath(path)}'\n")

    cmd = [
        "ffmpeg", "-y",
        "-f", "concat",
        "-safe", "0",
        "-i", concat_path,
        "-c", "copy",
        output_path,
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"ffmpeg concat failed:\n{result.stderr}")

    os.remove(intro_path)
    os.remove(outro_path)

    title_card_duration = 3 * 2
    return sum(c["duration_seconds"] for c in clips) + title_card_duration
