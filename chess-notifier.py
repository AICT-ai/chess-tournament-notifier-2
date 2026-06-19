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
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
        "Accept-Language": "tr-TR,tr;q=0.9",
        "Referer": "https://www.izmir.tsf.org.tr/",
    }
    r = requests.get(URL, headers=headers, timeout=15)
    soup = BeautifulSoup(r.text, "html.parser")

    tournaments = []
    seen_hrefs = set()

    for h2 in soup.find_all("h2"):
        a = h2.find("a")
        if a and "/turnuvalar/" in a.get("href", ""):
            href = a["href"]
            if not href.startswith("http"):
                href = "https://www.izmir.tsf.org.tr" + href
            title = a.get_text(strip=True)
            if href not in seen_hrefs and title:
                tournaments.append({"id": href, "title": title, "url": href})
                seen_hrefs.add(href)

    for a in soup.select("ol li a, ul li a"):
        href = a.get("href", "")
        if "/turnuvalar/" in href:
            if not href.startswith("http"):
                href = "https://www.izmir.tsf.org.tr" + href
            title = a.get_text(strip=True)
            if href not in seen_hrefs and title:
                tournaments.append({"id": href, "title": title, "url": href})
                seen_hrefs.add(href)

    return tournaments


def send_telegram(text):
    api_url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    payload = {
        "chat_id": CHAT_ID,
        "text": text,
        "parse_mode": "HTML",
    }
    requests.post(api_url, json=payload, timeout=10)


def main():
    seen = load_seen()
    print("Bot başladı — İzmir TSF takip aktif")

    if not seen:
        print("İlk çalıştırma: mevcut turnuvalar kaydediliyor...")
        tournaments = get_tournaments()
        for t in tournaments:
            seen.add(t["id"])
        save_seen(seen)
        send_telegram(
            f"✅ <b>İzmir TSF Turnuva Botu aktif!</b>\n"
            f"Şu an <b>{len(seen)}</b> turnuva mevcut.\n"
            f"Yeni turnuva eklendiğinde buraya bildireceğim ♟️"
        )
        print(f"{len(seen)} turnuva kaydedildi.")

    while True:
        try:
            print("Kontrol ediliyor...")
            tournaments = get_tournaments()
            print(f"Bulunan: {len(tournaments)} turnuva")
            for t in tournaments:
                if t["id"] not in seen:
                    print(f"YENİ: {t['title']}")
                    send_telegram(
                        f"♟️ <b>YENİ TURNUVA!</b>\n\n"
                        f"🏆 {t['title']}\n"
                        f"🔗 <a href=\"{t['url']}\">Detaylar için tıklayın</a>"
                    )
                    seen.add(t["id"])
                    save_seen(seen)
        except Exception as e:
            print(f"Hata: {e}")

        time.sleep(300)


if __name__ == "__main__":
    main()
