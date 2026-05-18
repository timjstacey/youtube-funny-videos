import os

SUBREDDITS = [
    "aww",
    "AnimalsBeingDerps",
    "AnimalsBeingBros",
    "birdsbeingbirds",
    "zoomies",
    "rarepuppers",
    "WhatsWrongWithYourCat",
    "AnimalsBeingJerks",
    "Eyebleach",
    "likeus",
    "babyelephantgifs",
    "otters",
]

SORT = "top"
TIME_FILTER = "week"

TARGET_DURATION_SECONDS = 600
CLIP_MIN_SECONDS = 5
CLIP_MAX_SECONDS = 120
SHORT_MAX_SECONDS = 60
SHORTS_PER_RUN = 5
CLEANUP_DAYS = 7

OUTPUT_RESOLUTION = (1920, 1080)
MIN_RESOLUTION = (1280, 720)

CHANNEL_NAME = "FunnyAnimalVideos2k26"

ASSETS_DIR = "assets"
SUBSCRIBE_BANNER = os.path.join(ASSETS_DIR, "banner_subscribe.png")

DB_PATH = "data/videos.db"
DOWNLOADS_DIR = "data/downloads"
OUTPUT_DIR = "data/output"

USER_AGENT = "FunnyAnimalVideos2k26/1.0"

YT_CLIENT_ID = os.environ.get("YT_CLIENT_ID")
YT_CLIENT_SECRET = os.environ.get("YT_CLIENT_SECRET")
YT_REFRESH_TOKEN = os.environ.get("YT_REFRESH_TOKEN")
