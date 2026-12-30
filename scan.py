"""Airdrop Avcisi v4: RSS haber on elemesi. Odul dogrulamaz veya talep etmez."""
import json
import re
import html
import pathlib
import urllib.request
import urllib.parse
import xml.etree.ElementTree as ET
from datetime import datetime, timezone, timedelta
from email.utils import parsedate_to_datetime
from difflib import SequenceMatcher

ROOT = pathlib.Path(__file__).resolve().parent
SOURCES_FILE = ROOT / "sources.json"
OUTPUT_FILE = ROOT / "feed.json"
MAX_ITEMS = 100
MAX_NEWS_AGE_DAYS = 60

AIRDROP = ("airdrop", "token giveaway", "token rewards", "free crypto", "learn and earn", "testnet rewards", "token distribution", "ücretsiz coin")
GUIDE = ("best airdrops", "top airdrops", "upcoming airdrops", "airdrop guide", "airdrop list", "how to claim", "best crypto airdrops", "top upcoming", "airdrop calendar", "airdrops to watch", "airdrop rehberi")
RISK = ("futures trading", "futures volume", "margin trading", "leveraged trading", "trading volume", "minimum deposit", "deposit required", "net deposit", "staking required", "stake to earn", "buy to qualify", "purchase required", "perpetual trading", "provide liquidity", "liquidity provision", "vadeli işlem", "kaldıraçlı işlem", "para yatırma", "satın alma şartı")
FREE = ("free airdrop", "free testnet", "free quests", "no deposit required", "without investment", "zero cost", "social tasks", "daily check-in", "community tasks", "ücretsiz görev", "ücretsiz katılım", "para yatırmadan")
POINTS = ("points campaign", "earn points", "reward points", "xp rewards", "points program", "puan kazan")
SPECULATIVE = ("potential airdrop", "rumored airdrop", "unconfirmed", "speculative", "possible token", "may launch", "no token confirmed")
EXPIRED = ("campaign ended", "airdrop ended", "claim closed", "registration closed", "event has ended", "campaign expired", "kampanya sona erdi")


def clean(value):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html.unescape(value or ""))).strip()


def has(text, terms):
    return any(term in text for term in terms)


def parse_date(value):
    try:
        if not value:
            return None
        dt = parsedate_to_datetime(value)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc).isoformat()
    except (ValueError, TypeError, IndexError):
        return None


def normalize_title(value):
    value = re.sub(r"[^a-z0-9çğıöşü\s]", " ", value.lower())
    value = re.sub(r"\b(2025|2026|2027|crypto|cryptocurrency)\b", " ", value)
    return re.sub(r"\s+", " ", value).strip()


def similar_titles(a, b):
    a, b = normalize_title(a), normalize_title(b)
    return bool(a and b and SequenceMatcher(None, a, b).ratio() >= 0.88)


def classify(title, description, published):
    text = (title + " " + description).lower()
    if has(title.lower(), GUIDE):
        return "guide", ["Genel rehber: tek bir kampanya degil", "Projeleri ayri ayri incele"]
    if has(text, EXPIRED):
        return "red", ["Metinde sona erme ifadesi bulundu"]
    if has(text, RISK):
        return "red", ["Metinde sermaye veya riskli islem ifadesi bulundu; resmi kosullari kontrol et"]
    if published:
        try:
            if datetime.fromisoformat(published) < datetime.now(timezone.utc) - timedelta(days=MAX_NEWS_AGE_DAYS):
                return "red", ["Haber 60 gunden eski; kampanya durumu bilinmiyor"]
        except ValueError:
            pass
    reasons = []
    if has(text, POINTS):
        reasons.append("Puanlar satilabilir token garantisi degildir")
    if has(text, SPECULATIVE):
        reasons.append("Token dagitimi kesin olmayabilir")
    reasons.append("Ucretsiz katilim ifadesi var; resmi sartlar dogrulanmali" if has(text, FREE) else "Ucretsiz katilim dogrulanmadi")
    reasons.extend(["Turkiye uygunlugu kontrol edilmeli", "Binance TR destegi ve yatirma agi kontrol edilmeli"])
    return "yellow", reasons


def fetch_feed(url):
    if urllib.parse.urlparse(url).scheme != "https":
        raise ValueError("RSS adresi HTTPS olmali")
    req = urllib.request.Request(url, headers={"User-Agent": "AirdropAvcisi/4.0 RSS Reader"})
    with urllib.request.urlopen(req, timeout=20) as response:
        data = response.read(1_500_000)
    root = ET.fromstring(data)
    result = []
    for entry in root.findall(".//item")[:50]:
        title = clean(entry.findtext("title"))
        description = clean(entry.findtext("description"))
        link = (entry.findtext("link") or "").strip()
        published = parse_date(entry.findtext("pubDate"))
        if not has((title + " " + description).lower(), AIRDROP):
            continue
        if urllib.parse.urlparse(link).scheme != "https":
            continue
        category, reasons = classify(title, description, published)
        result.append({"title": title[:200], "url": link, "source": urllib.parse.urlparse(url).hostname,
                       "published": published, "description": description[:500], "category": category,
                       "category_tr": {"guide": "Genel rehber", "red": "Uygun degil", "yellow": "Incelenmeli"}[category],
                       "reasons": reasons, "status": "Dogrulanmamis haber", "verified": False,
                       "free_confirmed": False, "binance_tr_confirmed": False})
    return result


def main():
    config = json.loads(SOURCES_FILE.read_text(encoding="utf-8"))
    feeds = config.get("feeds", [])
    if not isinstance(feeds, list) or not feeds:
        raise ValueError("sources.json icinde feeds listesi bos")
    all_items = []
    successes = 0
    for url in feeds:
        try:
            found = fetch_feed(url)
            all_items.extend(found)
            successes += 1
            print("Kaynak okundu:", url, "Haber:", len(found))
        except Exception as error:
            print("RSS hatasi:", url, type(error).__name__, str(error)[:150])
    if successes == 0:
        raise RuntimeError("Tum RSS kaynaklari basarisiz; eski feed.json korunuyor")
    all_items.sort(key=lambda x: x["published"] or "", reverse=True)
    unique = []
    seen_urls = set()
    for item in all_items:
        if item["url"] in seen_urls or any(similar_titles(item["title"], x["title"]) for x in unique):
            continue
        seen_urls.add(item["url"])
        unique.append(item)
        if len(unique) >= MAX_ITEMS:
            break
    counts = {name: sum(x["category"] == name for x in unique) for name in ("green", "yellow", "red", "guide")}
    output = {"version": "4.0", "updated": datetime.now(timezone.utc).isoformat(),
              "summary": {"total": len(unique), **counts}, "items": unique}
    OUTPUT_FILE.write_text(json.dumps(output, ensure_ascii=False, indent=2), encoding="utf-8")
    print("Tarama tamamlandi:", output["summary"])


if __name__ == "__main__":
    main()
