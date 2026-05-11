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


def upload_video(youtube, file_path: str, title: str, description: str, category_id: str = "15") -> str:
    body = {
        "snippet": {
            "title": title,
            "description": description,
            "categoryId": category_id,
        },
        "status": {
            "privacyStatus": "public",
        },
    }
    media = googleapiclient.http.MediaFileUpload(
        file_path,
        mimetype="video/mp4",
        chunksize=1024 * 1024 * 5,
        resumable=True,
    )
    request = youtube.videos().insert(part="snippet,status", body=body, media_body=media)

    response = None
    while response is None:
        status, response = request.next_chunk()
        if status:
            print(f"Upload {int(status.progress() * 100)}%")

    return response["id"]
