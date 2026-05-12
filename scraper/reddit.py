import json
import time
import urllib.error
import urllib.request

USER_AGENT = "FunnyAminalVideos2k26/1.0"
VIDEO_DOMAINS = {"v.redd.it", "i.imgur.com", "imgur.com", "redgifs.com", "gfycat.com"}


def fetch_posts(subreddit: str, limit: int = 100) -> list[dict]:
    url = f"https://www.reddit.com/r/{subreddit}/top.json?t=week&limit={limit}"
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})

    with urllib.request.urlopen(req, timeout=15) as resp:
        data = json.loads(resp.read())

    posts = []
    for child in data["data"]["children"]:
        p = child["data"]
        if p.get("is_video") or p.get("domain") in VIDEO_DOMAINS:
            posts.append({
                "id": p["id"],
                "url": p["url"],
                "title": p["title"],
                "author": p["author"],
                "subreddit": p["subreddit"],
                "score": p.get("score", 0),
                "is_video": p.get("is_video", False),
                "domain": p.get("domain", ""),
            })
    return posts


def fetch_all(subreddits: list[str]) -> list[dict]:
    seen = set()
    results = []
    for sub in subreddits:
        try:
            posts = fetch_posts(sub)
            for post in posts:
                if post["id"] not in seen:
                    seen.add(post["id"])
                    results.append(post)
            print(f"  r/{sub}: {len(posts)} video posts")
        except urllib.error.HTTPError as e:
            print(f"  r/{sub}: skipped ({e.code} {e.reason})")
        except Exception as e:
            print(f"  r/{sub}: skipped ({e})")
        time.sleep(1)
    results.sort(key=lambda p: p["score"], reverse=True)
    return results
