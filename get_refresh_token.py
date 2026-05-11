#!/usr/bin/env python3
"""
One-time script to obtain a YouTube OAuth2 refresh token.

Usage:
    1. Download OAuth client secret JSON from Google Cloud Console
    2. python get_refresh_token.py --client-secret client_secret.json
    3. Copy the printed values into .env
"""
import argparse
import json

from google_auth_oauthlib.flow import InstalledAppFlow

SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--client-secret", required=True, help="Path to client_secret.json from Google Cloud Console")
    args = parser.parse_args()

    flow = InstalledAppFlow.from_client_secrets_file(args.client_secret, scopes=SCOPES)
    creds = flow.run_local_server(port=0)

    with open(args.client_secret) as f:
        secret_data = json.load(f)
    client = secret_data.get("installed") or secret_data.get("web")

    print("\nAdd these to your .env file:")
    print(f"YT_CLIENT_ID={client['client_id']}")
    print(f"YT_CLIENT_SECRET={client['client_secret']}")
    print(f"YT_REFRESH_TOKEN={creds.refresh_token}")


if __name__ == "__main__":
    main()
