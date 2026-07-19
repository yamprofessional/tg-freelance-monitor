import html
import os
import re
import time
import urllib.parse
from datetime import datetime

import requests
from bs4 import BeautifulSoup

from config import DEFAULT_CHANNELS, DEFAULT_KEYWORDS, EXCLUDE_KEYWORDS
from database import save_job

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/122.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "ru-RU,ru;q=0.9,en;q=0.8",
}

SKIP_DOMAINS = (
    "t.me",
    "telegram.me",
    "telegram.org",
    "github.com",
    "gitlab.com",
    "controller.bot",
    "controllerbot",
    "youtube.com",
    "youtu.be",
    "vk.com",
    "facebook.com",
    "twitter.com",
    "x.com",
    "instagram.com",
    "telegra.ph/file",
    "img.teletype.in",
    "teletype.in/files",
    "cdn4.cdn-telegram.org",
    "google.com/maps",
)


def clean_html(html_content):
    """Strip HTML tags, decode entities, preserve newlines."""
    if not html_content:
        return ""
    text = re.sub(r"<br\s*/?>", "\n", html_content, flags=re.I)
    text = re.sub(r"</p\s*>", "\n", text, flags=re.I)
    text = re.sub(r"<[^>]+>", "", text)
    text = html.unescape(text)
    # urllib unquote only if it looks URL-encoded
    if "%" in text:
        try:
            text = urllib.parse.unquote(text)
        except Exception:
            pass
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def extract_contacts(text, channel_username):
    """Find contact telegram usernames or links in the text."""
    contacts = []
    skip = {
        channel_username.lower(),
        "bot",
        "joinchat",
        "freelance",
        "share",
        "addstickers",
        "proxy",
        "socks",
        "iv",
    }

    usernames = re.findall(r"@([a-zA-Z0-9_]{5,32})", text or "")
    for username in usernames:
        if username.lower() not in skip:
            contacts.append(f"@{username}")

    tg_links = re.findall(r"(?:t\.me|telegram\.me)/([a-zA-Z0-9_+]{5,32})", text or "")
    for link in tg_links:
        if link.lower() not in skip and not link.startswith("+"):
            contacts.append(f"t.me/{link}")

    # Deduplicate preserving order
    seen = set()
    unique = []
    for c in contacts:
        key = c.lower()
        if key not in seen:
            seen.add(key)
            unique.append(c)
    return ", ".join(unique) if unique else None


def should_skip_url(url):
    if not url:
        return True
    url_lower = url.lower()
    return any(domain in url_lower for domain in SKIP_DOMAINS)


def fetch_external_job_text(url):
    """Fetch the text content of an external job description page."""
    if should_skip_url(url):
        return ""

    try:
        response = requests.get(url, headers=HEADERS, timeout=6, allow_redirects=True)
        if response.status_code != 200:
            return ""
        # Skip binary / huge pages
        content_type = (response.headers.get("Content-Type") or "").lower()
        if "text/html" not in content_type and "text/plain" not in content_type:
            return ""
        soup = BeautifulSoup(response.text, "html.parser")
        for element in soup(["script", "style", "header", "footer", "nav", "noscript", "iframe"]):
            element.decompose()
        text = soup.get_text(separator=" ")
        text = re.sub(r"\s+", " ", text).strip()
        # Cap length to keep DB and relevance checks reasonable
        return text[:8000]
    except Exception as e:
        print(f"Error fetching external job details from {url}: {e}")
    return ""


def send_telegram_notification(channel, clean_text, url):
    """Send a notification to the user via Telegram Bot API."""
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    chat_id = os.getenv("TELEGRAM_CHAT_ID")
    if not token or not chat_id:
        return

    preview = html.escape((clean_text or "")[:400])
    channel_safe = html.escape(str(channel))
    url_safe = html.escape(url or "", quote=True)

    text = (
        f"🎯 <b>Новый подходящий заказ!</b>\n"
        f"Канал: @{channel_safe}\n\n"
        f"{preview}…\n\n"
        f'🔗 <a href="{url_safe}">Открыть в Telegram</a>'
    )

    api_url = f"https://api.telegram.org/bot{token}/sendMessage"
    payload = {
        "chat_id": chat_id,
        "text": text,
        "parse_mode": "HTML",
        "disable_web_page_preview": True,
    }
    try:
        resp = requests.post(api_url, json=payload, timeout=8)
        if resp.status_code != 200:
            print(f"Telegram notify failed: {resp.status_code} {resp.text[:200]}")
    except Exception as e:
        print(f"Failed to send telegram notification: {e}")


def check_relevance(text, keywords, exclude_keywords):
    """True if text matches any keyword and no exclude keyword."""
    text_lower = (text or "").lower()

    for ex_keyword in exclude_keywords:
        if ex_keyword.lower() in text_lower:
            return False

    for keyword in keywords:
        kw = keyword.lower()
        # Short / ASCII tokens: word-boundary match to avoid false positives
        if len(kw) <= 4 or kw.isascii():
            pattern = rf"\b{re.escape(kw)}\b"
        else:
            pattern = re.escape(kw)

        if re.search(pattern, text_lower):
            return True
    return False


def is_older_than_days(timestamp_str, days=5):
    """True if ISO timestamp is older than `days` days."""
    if not timestamp_str:
        return False
    try:
        ts = timestamp_str.replace("Z", "+00:00")
        post_time = datetime.fromisoformat(ts)
        if post_time.tzinfo is not None:
            now = datetime.now(post_time.tzinfo)
        else:
            now = datetime.now()
        return (now - post_time).days > days
    except Exception as e:
        print(f"Error parsing date {timestamp_str}: {e}")
        return False


def scrape_channel(channel_username):
    """Scrape the public web page of a Telegram channel. Returns new relevant count."""
    url = f"https://t.me/s/{channel_username}"
    print(f"Scraping {url}...")

    try:
        response = requests.get(url, headers=HEADERS, timeout=15)
        if response.status_code != 200:
            print(f"Failed to fetch {channel_username}: Status {response.status_code}")
            return 0

        soup = BeautifulSoup(response.text, "html.parser")
        message_wraps = soup.find_all("div", class_="tgme_widget_message_wrap")

        new_jobs_count = 0

        for wrap in message_wraps:
            msg_div = wrap.find("div", class_="tgme_widget_message")
            if not msg_div:
                continue

            data_post = msg_div.get("data-post", "")
            if not data_post or "/" not in data_post:
                continue

            channel, message_id = data_post.split("/", 1)

            text_div = wrap.find("div", class_="tgme_widget_message_text")
            if not text_div:
                continue

            raw_text = str(text_div)
            clean_text = clean_html(raw_text)

            time_tag = wrap.find("time", class_="time")
            if time_tag and time_tag.get("datetime"):
                timestamp = time_tag.get("datetime")
            else:
                timestamp = datetime.now().isoformat()

            if is_older_than_days(timestamp, 5):
                continue

            post_url = f"https://t.me/{channel}/{message_id}"

            # Crawl first *useful* external job link (skip t.me etc.)
            external_text = ""
            for a in text_div.find_all("a"):
                href = a.get("href") or ""
                if not href.startswith("http"):
                    continue
                if should_skip_url(href):
                    continue
                print(f"Found external job link: {href}. Crawling...")
                ext_desc = fetch_external_job_text(href)
                if ext_desc:
                    print(f"Crawled description size: {len(ext_desc)} characters.")
                    external_text = ext_desc
                break

            combined_text = f"{clean_text} {external_text}".strip()
            is_relevant = (
                1
                if check_relevance(combined_text, DEFAULT_KEYWORDS, EXCLUDE_KEYWORDS)
                else 0
            )

            contact = extract_contacts(clean_text, channel_username)

            saved, is_new = save_job(
                channel=channel,
                message_id=message_id,
                raw_text=raw_text,
                clean_text=clean_text,
                crawled_description=external_text or None,
                timestamp=timestamp,
                is_relevant=is_relevant,
                contact=contact,
                url=post_url,
            )

            if saved and is_relevant and is_new:
                new_jobs_count += 1
                send_telegram_notification(channel, clean_text, post_url)

        print(
            f"Finished scraping {channel_username}. "
            f"Found {new_jobs_count} new relevant jobs."
        )
        return new_jobs_count

    except Exception as e:
        print(f"Error scraping {channel_username}: {e}")
        return 0


def scrape_all():
    """Scrape all configured channels."""
    total_added = 0
    for idx, ch in enumerate(DEFAULT_CHANNELS):
        if idx > 0:
            time.sleep(2.5)
        total_added += scrape_channel(ch["username"])
    print(f"Scrape cycle complete. Total new relevant jobs added: {total_added}")
    return total_added


if __name__ == "__main__":
    scrape_all()
