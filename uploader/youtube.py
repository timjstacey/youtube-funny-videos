import os
import subprocess

import google.oauth2.credentials
import googleapiclient.discovery
import googleapiclient.http


def build_youtube_client(client_id: str, client_secret: str, refresh_token: str):
    creds = google.oauth2.credentials.Credentials(
        token=None,
        refresh_token=refresh_token,
        client_id=client_id,
        client_secret=client_secret,
        token_uri="https://oauth2.googleapis.com/token",
        scopes=[
            "https://www.googleapis.com/auth/youtube.upload",
            "https://www.googleapis.com/auth/youtube.readonly",
        ],
    )
    return googleapiclient.discovery.build("youtube", "v3", credentials=creds)


def generate_title(episode: int, channel_name: str) -> str:
    return f"{channel_name} - Funny Animal Compilation #{episode}"


def generate_description(episode: int, clips: list[dict], channel_name: str) -> str:
    lines = [
        f"Funny animal compilation #{episode} from {channel_name}",
        "",
        "Sources:",
    ]
    for clip in clips:
        lines.append(
            f"- {clip['title']} — u/{clip['username']} "
            f"(https://reddit.com/r/{clip['subreddit']}/comments/{clip['id']}/)"
        )
    lines += ["", "#animals #funny #compilation"]
    return "\n".join(lines)


def generate_thumbnail(video_path: str, output_path: str, offset_seconds: int = 30):
    """Extract a frame from the video at offset_seconds as a JPEG thumbnail."""
    cmd = [
        "ffmpeg", "-y",
        "-ss", str(offset_seconds),
        "-i", video_path,
        "-frames:v", "1",
        "-q:v", "2",
        output_path,
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"ffmpeg thumbnail extraction failed:\n{result.stderr}")


def generate_short_title(clip: dict) -> str:
    base = clip["title"][:80].rstrip()
    return f"{base} #Shorts"


def generate_short_description(clip: dict, channel_name: str) -> str:
    return (
        f"{channel_name}\n\n"
        f"Source: {clip['title']} — u/{clip['username']} "
        f"(https://reddit.com/r/{clip['subreddit']}/comments/{clip['id']}/)\n\n"
        "#Shorts #animals #funny"
    )


def upload_short(youtube, file_path: str, title: str, description: str, category_id: str = "15") -> str:
    body = {
        "snippet": {
            "title": title,
            "description": description,
            "categoryId": category_id,
        },
        "status": {
            "privacyStatus": "public",
            "selfDeclaredMadeForKids": False,
            "embeddable": True,
            "publicStatsViewable": True,
            "license": "youtube",
        },
        "contentRating": {},
    }
    media = googleapiclient.http.MediaFileUpload(
        file_path,
        mimetype="video/mp4",
        chunksize=1024 * 1024 * 5,
        resumable=True,
    )
    request = youtube.videos().insert(part="snippet,status,contentRating", body=body, media_body=media)

    response = None
    while response is None:
        status, response = request.next_chunk()
        if status:
            print(f"  Upload {int(status.progress() * 100)}%")

    return response["id"]


def upload_thumbnail(youtube, video_id: str, thumbnail_path: str):
    media = googleapiclient.http.MediaFileUpload(thumbnail_path, mimetype="image/jpeg")
    youtube.thumbnails().set(videoId=video_id, media_body=media).execute()
    print("Thumbnail uploaded")


def upload_video(youtube, file_path: str, title: str, description: str, category_id: str = "15") -> str:
    body = {
        "snippet": {
            "title": title,
            "description": description,
            "categoryId": category_id,
        },
        "status": {
            "privacyStatus": "public",
            "selfDeclaredMadeForKids": False,
            "embeddable": True,
            "publicStatsViewable": True,
            "license": "youtube",
        },
        "contentRating": {},
    }
    media = googleapiclient.http.MediaFileUpload(
        file_path,
        mimetype="video/mp4",
        chunksize=1024 * 1024 * 5,
        resumable=True,
    )
    request = youtube.videos().insert(part="snippet,status,contentRating", body=body, media_body=media)

    response = None
    while response is None:
        status, response = request.next_chunk()
        if status:
            print(f"Upload {int(status.progress() * 100)}%")

    return response["id"]
