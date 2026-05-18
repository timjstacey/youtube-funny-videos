import glob
import json
import os
import subprocess
import time


def probe_clip(file_path: str) -> dict | None:
    try:
        result = subprocess.run(
            ["ffprobe", "-v", "quiet", "-print_format", "json", "-show_streams", file_path],
            capture_output=True, text=True, check=True,
        )
        streams = json.loads(result.stdout).get("streams", [])
        video = next((s for s in streams if s["codec_type"] == "video"), None)
        if not video:
            return None
        return {
            "duration_seconds": float(video.get("duration", 0)),
            "width": int(video["width"]),
            "height": int(video["height"]),
        }
    except Exception:
        return None


def validate_clip(probe: dict, min_seconds: float, max_seconds: float, min_resolution: tuple) -> bool:
    if not (min_seconds <= probe["duration_seconds"] <= max_seconds):
        return False
    if probe["width"] <= probe["height"]:
        return False
    if probe["width"] < min_resolution[0] and probe["height"] < min_resolution[1]:
        return False
    return True


def _is_rate_limit_error(e: Exception) -> bool:
    return "429" in str(e) or "Too Many Requests" in str(e)


def _is_not_found_error(e: Exception) -> bool:
    return "404" in str(e) or "Not Found" in str(e)


def download_clip(post: dict, output_dir: str, max_retries: int = 3) -> dict | None:
    os.makedirs(output_dir, exist_ok=True)
    post_id = post["id"]
    output_template = os.path.join(output_dir, f"{post_id}.%(ext)s")

    import yt_dlp
    ydl_opts = {
        "format": "bestvideo[height>=720][ext=mp4]+bestaudio[ext=m4a]/bestvideo[height>=720]+bestaudio/best[height>=720]/best",
        "outtmpl": output_template,
        "merge_output_format": "mp4",
        "quiet": True,
    }

    for attempt in range(1, max_retries + 1):
        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                ydl.download([post["url"]])
            time.sleep(5)
            break
        except Exception as e:
            for f in glob.glob(os.path.join(output_dir, f"{post_id}.*")):
                os.remove(f)
            if _is_not_found_error(e):
                print(f"Download failed for {post_id}: {e}")
                return None
            if _is_rate_limit_error(e) and attempt < max_retries:
                wait = 30 * (2 ** (attempt - 1))  # 30s, 60s, 120s
                print(f"  Rate limited — waiting {wait}s before retry {attempt}/{max_retries - 1}")
                time.sleep(wait)
                continue
            print(f"Download failed for {post_id}: {e}")
            return None

    matches = glob.glob(os.path.join(output_dir, f"{post_id}.*"))
    if not matches:
        return None
    file_path = matches[0]

    probe = probe_clip(file_path)
    if not probe:
        os.remove(file_path)
        return None

    return {
        "id": post_id,
        "url": post["url"],
        "title": post["title"],
        "username": post["author"],
        "subreddit": post["subreddit"],
        "score": post.get("score", 0),
        "duration_seconds": probe["duration_seconds"],
        "width": probe["width"],
        "height": probe["height"],
        "file_path": file_path,
    }
