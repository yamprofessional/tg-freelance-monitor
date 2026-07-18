import os
import requests
from bs4 import BeautifulSoup
import re
from datetime import datetime, timedelta
import urllib.parse
import time
from config import DEFAULT_CHANNELS, DEFAULT_KEYWORDS, EXCLUDE_KEYWORDS
from database import save_job

HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/115.0.0.0 Safari/537.36'
}

def clean_html(html_content):
    """Strip HTML tags and clean up whitespace."""
    if not html_content:
        return ""
    # Replace br tags with newlines
    text = re.sub(r'<br\s*/?>', '\n', html_content)
    # Strip remaining HTML tags
    text = re.sub(r'<[^>]+>', '', text)
    # Decode HTML entities
    text = urllib.parse.unquote(text)
    # Clean up multiple spaces but preserve newlines
    text = re.sub(r'[ \t]+', ' ', text)
    return text.strip()

def extract_contacts(text, channel_username):
    """Find contact telegram usernames or links in the text."""
    contacts = []
    # Match @username (excluding the channel's own username)
    usernames = re.findall(r'@([a-zA-Z0-9_]{5,32})', text)
    for username in usernames:
        if username.lower() != channel_username.lower() and username.lower() not in ['bot', 'joinchat', 'freelance']:
            contacts.append(f"@{username}")
            
    # Match t.me links
    tg_links = re.findall(r't\.me/([a-zA-Z0-9_+]{5,32})', text)
    for link in tg_links:
        if link.lower() != channel_username.lower() and link.lower() not in ['bot', 'joinchat', 'freelance']:
            contacts.append(f"t.me/{link}")
            
    # Remove duplicates
    contacts = list(set(contacts))
    return ", ".join(contacts) if contacts else None

def fetch_external_job_text(url):
    """Fetch the text content of an external job description page."""
    if not url:
        return ""
    # Exclude common non-job websites, social media, or bot system links
    url_lower = url.lower()
    skip_domains = [
        't.me', 'telegram.me', 'telegram.org', 'github.com', 'gitlab.com',
        'controller.bot', 'controllerbot', 'youtube.com', 'youtu.be',
        'vk.com', 'facebook.com', 'twitter.com', 'instagram.com', 
        'telegra.ph/file', 'img.teletype.in', 'teletype.in/files'
    ]
    if any(domain in url_lower for domain in skip_domains):
        return ""
        
    try:
        response = requests.get(url, headers=HEADERS, timeout=4)
        if response.status_code == 200:
            soup = BeautifulSoup(response.text, 'html.parser')
            # Remove scripts, styles, headers, footers and navigation
            for element in soup(['script', 'style', 'header', 'footer', 'nav', 'noscript']):
                element.decompose()
            text = soup.get_text(separator=' ')
            # Clean up whitespace
            text = re.sub(r'[ \t\r\n]+', ' ', text)
            return text.strip()
    except Exception as e:
        print(f"Error fetching external job details from {url}: {e}")
    return ""

def send_telegram_notification(channel, clean_text, url):
    """Send a notification to the user via Telegram Bot API."""
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    chat_id = os.getenv("TELEGRAM_CHAT_ID")
    if not token or not chat_id:
        return
        
    text = (
        f"🎯 <b>Новый подходящий заказ!</b>\n"
        f"Канал: @{channel}\n\n"
        f"{clean_text[:400]}...\n\n"
        f"🔗 <a href='{url}'>Открыть в Telegram</a>"
    )
    
    api_url = f"https://api.telegram.org/bot{token}/sendMessage"
    payload = {
        "chat_id": chat_id,
        "text": text,
        "parse_mode": "HTML",
        "disable_web_page_preview": True
    }
    try:
        requests.post(api_url, json=payload, timeout=5)
    except Exception as e:
        print(f"Failed to send telegram notification: {e}")

def check_relevance(text, keywords, exclude_keywords):
    """Check if the text contains any of the target keywords and no exclude keywords."""
    text_lower = text.lower()
    
    # 1. Check exclude keywords first
    for ex_keyword in exclude_keywords:
        if ex_keyword.lower() in text_lower:
            return False
            
    # 2. Check target keywords
    for keyword in keywords:
        # Match keyword as a word boundary to avoid partial match (e.g. "site" inside "onsite" or "api" in "rapids")
        # unless it is a Russian root/stem like "парс" or "верст"
        if len(keyword) <= 4 or keyword.isascii():
            pattern = rf"\b{re.escape(keyword)}\b"
        else:
            pattern = re.escape(keyword)
            
        if re.search(pattern, text_lower):
            return True
    return False

def is_older_than_days(timestamp_str, days=5):
    """Check if the ISO timestamp is older than the specified number of days."""
    try:
        # datetime.fromisoformat handles offsets like +03:00 in Python 3.11+
        post_time = datetime.fromisoformat(timestamp_str)
        # Make now timezone-aware if post_time is timezone-aware
        if post_time.tzinfo is not None:
            now = datetime.now(post_time.tzinfo)
        else:
            now = datetime.now()
        
        delta = now - post_time
        return delta.days > days
    except Exception as e:
        print(f"Error parsing date {timestamp_str}: {e}")
        return False

def scrape_channel(channel_username):
    """Scrape the public web page of a Telegram channel."""
    url = f"https://t.me/s/{channel_username}"
    print(f"Scraping {url}...")
    
    try:
        response = requests.get(url, headers=HEADERS, timeout=15)
        if response.status_code != 200:
            print(f"Failed to fetch {channel_username}: Status {response.status_code}")
            return 0
            
        soup = BeautifulSoup(response.text, 'html.parser')
        message_wraps = soup.find_all('div', class_='tgme_widget_message_wrap')
        
        new_jobs_count = 0
        
        for wrap in message_wraps:
            msg_div = wrap.find('div', class_='tgme_widget_message')
            if not msg_div:
                continue
                
            data_post = msg_div.get('data-post', '')
            if not data_post or '/' not in data_post:
                continue
                
            channel, message_id = data_post.split('/', 1)
            
            # Extract text
            text_div = wrap.find('div', class_='tgme_widget_message_text')
            if not text_div:
                continue
                
            raw_text = str(text_div)
            clean_text = clean_html(raw_text)
            
            # Extract timestamp
            time_tag = wrap.find('time', class_='time')
            if time_tag and time_tag.get('datetime'):
                timestamp = time_tag.get('datetime')
            else:
                timestamp = datetime.now().isoformat()
                
            # Filter out jobs older than 5 days
            if is_older_than_days(timestamp, 5):
                continue
                
            # Post URL
            post_url = f"https://t.me/{channel}/{message_id}"
            
            # Check relevance
            # Extract external links from the post to parse target site descriptions too
            external_text = ""
            for a in text_div.find_all('a'):
                href = a.get('href', '')
                if href and href.startswith('http'):
                    href_lower = href.lower()
                    skip_domains = [
                        't.me', 'telegram.me', 'telegram.org', 'github.com', 'gitlab.com',
                        'controller.bot', 'controllerbot', 'youtube.com', 'youtu.be',
                        'vk.com', 'facebook.com', 'twitter.com', 'instagram.com',
                        'telegra.ph/file', 'img.teletype.in', 'teletype.in/files'
                    ]
                    if not any(skip in href_lower for skip in skip_domains):
                        print(f"Found external job link: {href}. Crawling for description...")
                    ext_desc = fetch_external_job_text(href)
                    if ext_desc:
                        print(f"Crawled description size: {len(ext_desc)} characters.")
                        external_text += " " + ext_desc
                    break # only crawl the first external link to save time/resources
            
            combined_text = clean_text + " " + external_text
            is_relevant = 1 if check_relevance(combined_text, DEFAULT_KEYWORDS, EXCLUDE_KEYWORDS) else 0
            
            # Extract contacts
            contact = extract_contacts(clean_text, channel_username)
            
            # Save to DB
            saved, is_new = save_job(
                channel=channel,
                message_id=message_id,
                raw_text=raw_text,
                clean_text=clean_text,
                crawled_description=external_text if external_text else None,
                timestamp=timestamp,
                is_relevant=is_relevant,
                contact=contact,
                url=post_url
            )
            
            if saved and is_relevant:
                if is_new:
                    new_jobs_count += 1
                    send_telegram_notification(channel, clean_text, post_url)
                
        print(f"Finished scraping {channel_username}. Found {new_jobs_count} relevant jobs.")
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
        total_added += scrape_channel(ch['username'])
    print(f"Scrape cycle complete. Total new relevant jobs added: {total_added}")
    return total_added

if __name__ == "__main__":
    scrape_all()
