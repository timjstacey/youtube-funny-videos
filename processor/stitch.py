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


def build_outro(banner_path: str, output_path: str, duration: int = 6, resolution: tuple = (1920, 1080)):
    w, h = resolution
    cmd = [
        "ffmpeg", "-y",
        "-f", "lavfi", "-i", f"color=black:size={w}x{h}:rate=30",
        "-loop", "1", "-i", banner_path,
        "-f", "lavfi", "-i", "anullsrc=channel_layout=stereo:sample_rate=44100",
        "-filter_complex",
        f"[1:v]scale={w}:-1[banner];[0:v][banner]overlay=(W-w)/2:(H-h)/2,fade=t=in:st=0:d=0.5[v]",
        "-map", "[v]", "-map", "2:a",
        "-t", str(duration),
        "-c:v", "libx264",
        "-c:a", "aac",
        output_path,
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"ffmpeg outro failed:\n{result.stderr}")


def stitch_clips(
    clips: list[dict],
    output_path: str,
    banner_path: str,
    work_dir: str,
) -> float:
    os.makedirs(work_dir, exist_ok=True)

    outro_path = os.path.join(work_dir, "outro.mp4")
    build_outro(banner_path, outro_path)

    concat_path = os.path.join(work_dir, "concat.txt")
    entries = [c["file_path"] for c in clips] + [outro_path]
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

    os.remove(outro_path)

    return sum(c["duration_seconds"] for c in clips) + 6
