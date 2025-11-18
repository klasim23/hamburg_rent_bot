import os
import time
import json
import requests
from bs4 import BeautifulSoup
from telegram import Bot
from telegram.ext import Updater, CommandHandler

# ------------------ CONFIG ------------------
TELEGRAM_TOKEN = os.environ.get("TELEGRAM_TOKEN")
CHAT_ID = os.environ.get("CHAT_ID")  # can be your numeric chat id or channel id
CHECK_INTERVAL = int(os.environ.get("CHECK_INTERVAL", "60"))  # seconds

if not TELEGRAM_TOKEN or not CHAT_ID:
    raise SystemExit("Set TELEGRAM_TOKEN and CHAT_ID environment variables before running.")

SEARCH_URLS = {
    "immowelt": "https://www.immowelt.de/liste/hamburg/wohnungen/mieten?price=0-600",
    "wg_gesucht": "https://www.wg-gesucht.de/wg-zimmer-in-Hamburg.90.0.1.0.html?rent_type=0&max_price=600",
    "ebay_klein": "https://www.ebay-kleinanzeigen.de/s-wohnung-mieten/hamburg/seite:1/c203l3340?maxPrice=600"
}

HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; rent-bot/1.0; +https://example.com)"}

SEEN_FILE = "seen.json"

# ------------------ UTIL ------------------
def load_seen():
    if os.path.exists(SEEN_FILE):
        try:
            with open(SEEN_FILE, "r", encoding="utf-8") as f:
                return set(json.load(f))
        except Exception:
            return set()
    return set()

def save_seen(seen):
    with open(SEEN_FILE, "w", encoding="utf-8") as f:
        json.dump(list(seen), f, ensure_ascii=False, indent=2)

def send_message(bot, text):
    try:
        bot.send_message(chat_id=CHAT_ID, text=text, disable_web_page_preview=False)
    except Exception as e:
        print("Failed to send message:", e)

# ------------------ PARSERS ------------------
def parse_immowelt(html):
    soup = BeautifulSoup(html, "html.parser")
    ads = []
    # Try to find common link patterns
    for a in soup.select("a[href]"):
        href = a["href"]
        if "/expose/" in href or "immowelt.de" in href:
            title = a.get_text(strip=True) or "Immowelt listing"
            url = href if href.startswith("http") else ("https://www.immowelt.de" + href)
            ads.append({"title": title, "url": url})
    # Deduplicate
    unique = {ad["url"]: ad for ad in ads}
    return list(unique.values())

def parse_wg_gesucht(html):
    soup = BeautifulSoup(html, "html.parser")
    ads = []
    # WG-Gesucht uses links like /anzeige/...
    for a in soup.select("a[href]"):
        href = a["href"]
        if "wg-gesucht.de/anzeige" in href or "/anzeige/" in href:
            title = a.get_text(strip=True) or "WG-Gesucht listing"
            url = href if href.startswith("http") else ("https://www.wg-gesucht.de" + href)
            ads.append({"title": title, "url": url})
    unique = {ad["url"]: ad for ad in ads}
    return list(unique.values())

def parse_ebay_klein(html):
    soup = BeautifulSoup(html, "html.parser")
    ads = []
    # eBay Kleinanzeigen listing links often contain '/s-anzeige/' or '/anzeige/'
    for a in soup.select("a[href]"):
        href = a["href"]
        if "/s-anzeige/" in href or "/anzeige/" in href or "ebay-kleinanzeigen.de" in href:
            title = a.get_text(strip=True) or "eBay Kleinanzeigen listing"
            url = href if href.startswith("http") else ("https://www.ebay-kleinanzeigen.de" + href)
            ads.append({"title": title, "url": url})
    unique = {ad["url"]: ad for ad in ads}
    return list(unique.values())

# ------------------ FETCH & CHECK ------------------
def fetch(url):
    try:
        r = requests.get(url, headers=HEADERS, timeout=15)
        if r.status_code == 200:
            return r.text
        else:
            print("Non-200 from", url, r.status_code)
    except Exception as e:
        print("Fetch error", url, e)
    return ""

def check_once(bot, seen):
    new = []
    # Immowelt
    html = fetch(SEARCH_URLS["immowelt"])
    if html:
        for ad in parse_immowelt(html):
            if ad["url"] not in seen:
                seen.add(ad["url"])
                new.append(("Immowelt", ad))
    # WG-Gesucht
    html = fetch(SEARCH_URLS["wg_gesucht"])
    if html:
        for ad in parse_wg_gesucht(html):
            if ad["url"] not in seen and ad["url"].startswith("https://www.wg-gesucht.de"):
                seen.add(ad["url"])
                new.append(("WG-Gesucht", ad))
    # eBay Kleinanzeigen
    html = fetch(SEARCH_URLS["ebay_klein"])
    if html:
        for ad in parse_ebay_klein(html):
            if ad["url"] not in seen:
                seen.add(ad["url"])
                new.append(("eBay-Kleinanzeigen", ad))
    # Send messages
    for source, ad in new:
        txt = f"🆕 Нове оголошення ({source}):\n{ad.get('title')}\n{ad.get('url')}\n\n(Ціна <= 600€)"
        send_message(bot, txt)
    return new, seen

# ------------------ TELEGRAM BOT ------------------
def start_command(update, context):
    update.message.reply_text("Бот активований. Я надсилатиму нові оголошення до 600 € у Гамбурзі.")

def main():
    bot = Bot(token=TELEGRAM_TOKEN)
    updater = Updater(bot=bot, use_context=True)
    dp = updater.dispatcher
    dp.add_handler(CommandHandler(\"start\", start_command))

    seen = load_seen()
    # Run an initial check
    try:
        new, seen = check_once(bot, seen)
        if new:
            print(f"Found {len(new)} new ads on startup.")
        save_seen(seen)
    except Exception as e:
        print("Initial check failed:", e)

    # Start periodic checking (simple loop) - polling keeps the process active
    updater.start_polling()
    print(\"Bot started. Entering checking loop.\")
    while True:
        try:
            new, seen = check_once(bot, seen)
            if new:
                save_seen(seen)
            time.sleep(CHECK_INTERVAL)
        except KeyboardInterrupt:
            print(\"Stopping...\")
            break
        except Exception as e:
            print(\"Error in main loop:\", e)
            time.sleep(30)

if __name__ == '__main__':
    main()
