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


def build_outro(channel_name: str, output_path: str, duration: int = 6, resolution: tuple = (1920, 1080)):
    w, h = resolution
    safe_name = channel_name.replace("'", "\\'").replace(":", "\\:")

    btn_w, btn_h = 500, 90
    btn_x = (w - btn_w) // 2
    btn_y = 420
    subscribe_y = btn_y + (btn_h - 48) // 2

    vf = ",".join([
        f"drawbox=x={btn_x}:y={btn_y}:w={btn_w}:h={btn_h}:color=red@1.0:t=fill",
        f"drawtext=text='Thanks for watching':fontcolor=white:fontsize=64:x=(w-text_w)/2:y=180",
        f"drawtext=text='{safe_name}':fontcolor=white@0.8:fontsize=36:x=(w-text_w)/2:y=275",
        f"drawtext=text='SUBSCRIBE':fontcolor=white:fontsize=48:x=(w-text_w)/2:y={subscribe_y}",
        f"drawtext=text='Like and Subscribe for more funny animals':fontcolor=white@0.8:fontsize=34:x=(w-text_w)/2:y=550",
        "fade=t=in:st=0:d=0.5",
    ])

    cmd = [
        "ffmpeg", "-y",
        "-f", "lavfi", "-i", f"color=black:size={w}x{h}:rate=30",
        "-f", "lavfi", "-i", f"anullsrc=channel_layout=stereo:sample_rate=44100",
        "-vf", vf,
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
    channel_name: str,
    work_dir: str,
) -> float:
    os.makedirs(work_dir, exist_ok=True)

    outro_path = os.path.join(work_dir, "outro.mp4")
    build_outro(channel_name, outro_path)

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
