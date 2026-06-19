import requests
import json
import time
import os
from bs4 import BeautifulSoup

BOT_TOKEN = os.getenv("BOT_TOKEN")
CHAT_ID = os.getenv("CHAT_ID")

if not BOT_TOKEN or not CHAT_ID:
    raise ValueError("BOT_TOKEN veya CHAT_ID eksik!")

SEEN_FILE = "seen_tournaments.json"
URL = "https://www.izmir.tsf.org.tr/turnuvalar"
BASE_URL = "https://www.izmir.tsf.org.tr"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Accept-Language": "tr-TR,tr;q=0.9",
    "Referer": "https://www.izmir.tsf.org.tr/",
}


def load_seen():
    try:
        with open(SEEN_FILE, "r") as f:
            return set(json.load(f))
    except:
        return set()


def save_seen(seen):
    with open(SEEN_FILE, "w") as f:
        json.dump(list(seen), f)


def get_tournaments():
    r = requests.get(URL, headers=HEADERS, timeout=15)
    soup = BeautifulSoup(r.text, "html.parser")

    tournaments = []
    seen_hrefs = set()

    for h2 in soup.find_all("h2"):
        a = h2.find("a")
        if a and "/turnuvalar/" in a.get("href", ""):
            href = a["href"]
            if not href.startswith("http"):
                href = BASE_URL + href
            title = a.get_text(strip=True)
            if href not in seen_hrefs and title:
                tournaments.append({"id": href, "title": title, "url": href})
                seen_hrefs.add(href)

    for a in soup.select("ol li a, ul li a"):
        href = a.get("href", "")
        if "/turnuvalar/" in href:
            if not href.startswith("http"):
                href = BASE_URL + href
            title = a.get_text(strip=True)
            if href not in seen_hrefs and title:
                tournaments.append({"id": href, "title": title, "url": href})
                seen_hrefs.add(href)

    return tournaments


def get_poster_image(tournament_url):
    """Turnuva sayfasındaki afiş resmini bulur."""
    try:
        r = requests.get(tournament_url, headers=HEADERS, timeout=15)
        soup = BeautifulSoup(r.text, "html.parser")
        # İlk büyük resmi bul (afiş genellikle ilk img)
        for img in soup.find_all("img"):
            src = img.get("src", "")
            # PDF ikonlarını ve logo/banner'ları atla
            if any(x in src for x in ["pdf", "banner", "logo", "icon", "jce"]):
                continue
            if src.endswith((".jpg", ".jpeg", ".png")):
                if not src.startswith("http"):
                    src = BASE_URL + src
                return src
    except Exception as e:
        print(f"Afiş bulunamadı: {e}")
    return None


def send_telegram_photo(image_url, caption):
    """Telegram'a fotoğraf + caption gönderir."""
    try:
        api_url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendPhoto"
        payload = {
            "chat_id": CHAT_ID,
            "photo": image_url,
            "caption": caption,
            "parse_mode": "HTML",
        }
        resp = requests.post(api_url, json=payload, timeout=15)
        resp.raise_for_status()
        return True
    except Exception as e:
        print(f"Fotoğraf gönderilemedi: {e}")
        return False


def send_telegram_text(text):
    """Telegram'a sadece metin gönderir."""
    api_url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    payload = {
        "chat_id": CHAT_ID,
        "text": text,
        "parse_mode": "HTML",
    }
    requests.post(api_url, json=payload, timeout=10)


def send_tournament_notification(tournament):
    """Turnuva için afiş varsa fotoğraflı, yoksa metinli bildirim gönderir."""
    title = tournament["title"]
    url = tournament["url"]
    caption = (
        f"♟️ <b>YENİ TURNUVA!</b>\n\n"
        f"🏆 {title}\n"
        f"🔗 <a href=\"{url}\">Detaylar için tıklayın</a>"
    )

    poster = get_poster_image(url)
    if poster:
        success = send_telegram_photo(poster, caption)
        if not success:
            send_telegram_text(caption)
    else:
        send_telegram_text(caption)


def main():
    seen = load_seen()
    print("Bot başladı — İzmir TSF takip aktif")

    if not seen:
        print("İlk çalıştırma: mevcut turnuvalar kaydediliyor...")
        tournaments = get_tournaments()
        for t in tournaments:
            seen.add(t["id"])
        save_seen(seen)

        # En son turnuvanın afişini gönder
        if tournaments:
            latest = tournaments[0]
            print(f"En son turnuva afişi gönderiliyor: {latest['title']}")
            poster = get_poster_image(latest["url"])
            caption = (
                f"✅ <b>İzmir TSF Turnuva Botu aktif!</b>\n"
                f"Şu an <b>{len(seen)}</b> turnuva mevcut.\n\n"
                f"📌 <b>En son turnuva:</b>\n"
                f"🏆 {latest['title']}\n"
                f"🔗 <a href=\"{latest['url']}\">Detaylar için tıklayın</a>"
            )
            if poster:
                success = send_telegram_photo(poster, caption)
                if not success:
                    send_telegram_text(caption)
            else:
                send_telegram_text(caption)
        print(f"{len(seen)} turnuva kaydedildi.")

    while True:
        try:
            print("Kontrol ediliyor...")
            tournaments = get_tournaments()
            print(f"Bulunan: {len(tournaments)} turnuva")

            for t in tournaments:
                if t["id"] not in seen:
                    print(f"YENİ: {t['title']}")
                    send_tournament_notification(t)
                    seen.add(t["id"])
                    save_seen(seen)

        except Exception as e:
            print(f"Hata: {e}")

        time.sleep(300)


if __name__ == "__main__":
    main()
