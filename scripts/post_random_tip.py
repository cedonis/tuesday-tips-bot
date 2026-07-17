#!/usr/bin/env python3
"""
Posts a random past "Tuesday Tips" article from Ultiworld to a Discord
channel via webhook.

How it works:
1. On first run, it crawls the entire Ultiworld Tuesday Tips tag archive
   (https://ultiworld.com/tag/tuesday-tips/) and caches every article whose
   title contains "Tuesday Tips" into data/tuesday_tips.json.
2. On later runs, it only re-checks the first few archive pages for
   newly-published tips and adds any it finds to the cache.
3. It picks one article at random from the full cache and posts it to
   Discord using the webhook URL in the DISCORD_WEBHOOK_URL environment
   variable.

The cache file is committed back to the repo by the GitHub Actions
workflow, so the backfill only ever has to happen once.
"""
import json
import os
import random
import re
import sys
import time
from pathlib import Path

import requests
from bs4 import BeautifulSoup

BASE_TAG_URL = "https://ultiworld.com/tag/tuesday-tips/"
CACHE_PATH = Path(__file__).resolve().parent.parent / "data" / "tuesday_tips.json"
ARTICLE_URL_RE = re.compile(r"^https://ultiworld\.com/\d{4}/\d{2}/\d{2}/[^/?#]+/?$")
MAX_PAGES = 60  # safety cap so a bug can't loop forever
REQUEST_HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; TuesdayTipsBot/1.0)"}


def fetch_page_links(page_num: int):
    """Return {url: title} for Tuesday Tips articles linked on one archive page,
    or None if the page doesn't exist (end of archive)."""
    url = BASE_TAG_URL if page_num == 1 else f"{BASE_TAG_URL}page/{page_num}/"
    resp = requests.get(url, headers=REQUEST_HEADERS, timeout=20)
    if resp.status_code == 404:
        return None
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")

    found = {}
    for a in soup.find_all("a", href=True):
        href = a["href"].strip()
        text = a.get_text(strip=True)
        if not text or not ARTICLE_URL_RE.match(href):
            continue
        if "tuesday tips" in text.lower():
            found[href] = text
    return found


def load_cache() -> dict:
    if CACHE_PATH.exists():
        with open(CACHE_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}


def save_cache(articles: dict):
    CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(CACHE_PATH, "w", encoding="utf-8") as f:
        json.dump(articles, f, ensure_ascii=False, indent=2, sort_keys=True)


def refresh_cache(full_backfill: bool) -> dict:
    articles = load_cache()
    pages_to_check = MAX_PAGES if full_backfill else 3

    for page_num in range(1, pages_to_check + 1):
        page_links = fetch_page_links(page_num)
        if page_links is None:
            break  # ran off the end of the archive (404)
        new_count = sum(1 for href in page_links if href not in articles)
        articles.update(page_links)
        if page_num > 1 and new_count == 0 and not page_links:
            break  # empty page, nothing left to find
        if not full_backfill and new_count == 0 and page_num > 1:
            break  # incremental check: nothing new on this page, stop early
        time.sleep(0.5)  # be polite to Ultiworld's server

    save_cache(articles)
    return articles


def post_to_discord(webhook_url: str, title: str, url: str):
    payload = {
       "content": (
           "## Tuesday Tip der Woche :flying_disc:\n\n"
           "*In diesem Channel findet ihr die neusten Videos und Beiträge von einigen "
           "Ultimate Coaches. Wenn ihr kein Interesse an den Benachrichtungen habt, "
           "stellt diese über das Zahnrad-Icon oder den drei Punkten aus.  Dies ist "
           "eine automatische Benachrichtigung.*\n\n"
           f"**{title}**\n{url}"
       )
   }
    resp = requests.post(webhook_url, json=payload, timeout=20)
    resp.raise_for_status()


def main():
    webhook_url = os.environ.get("DISCORD_WEBHOOK_URL")
    if not webhook_url:
        print("ERROR: DISCORD_WEBHOOK_URL environment variable is not set.", file=sys.stderr)
        sys.exit(1)

    full_backfill = not CACHE_PATH.exists()
    if full_backfill:
        print("No cache found yet - doing a full backfill of the Tuesday Tips archive "
              "(this can take a minute or two)...")

    articles = refresh_cache(full_backfill=full_backfill)

    if not articles:
        print("ERROR: No Tuesday Tips articles were found. Ultiworld may have changed "
              "their page layout - check the ARTICLE_URL_RE / scraping logic.", file=sys.stderr)
        sys.exit(1)

    url, title = random.choice(list(articles.items()))
    print(f"Selected: {title} -> {url}")
    post_to_discord(webhook_url, title, url)
    print(f"Posted to Discord. Cache now holds {len(articles)} articles total.")


if __name__ == "__main__":
    main()
