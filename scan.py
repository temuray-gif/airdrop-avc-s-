dimport json
import re
import html
import pathlib
import urllib.request
import urllib.parse
import xml.etree.ElementTree as ET

from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

# ==========================================
# AIRDROP AVCISI V3
# Ucretsiz airdrop haber tarama ve filtreleme
# ==========================================

ROOT = pathlib.Path(__file__).parent

SOURCES_FILE = ROOT / "sources.json"
OUTPUT_FILE = ROOT / "feed.json"

MAX_ITEMS = 100
TIMEOUT = 20

# Riskli kampanya ifadeleri
RISK_TERMS = [
    "futures trading",
    "futures volume",
    "leveraged trading",
    "leverage",
    "margin trading",
    "trading volume",
    "minimum deposit",
    "deposit required",
    "net deposit",
    "stake to earn",
    "staking required",
    "buy to qualify",
    "purchase required",
    "perpetual trading",
    "vadeli işlem",
    "para yatırma",
    "kaldıraçlı işlem",
]

# Ucretsiz katilim ihtimali bulunan ifadeler
FREE_TERMS = [
    "free airdrop",
    "free testnet",
    "free mint",
    "no deposit required",
    "zero cost",
    "without investment",
    "social tasks",
    "community rewards",
    "learn and earn",
    "daily check-in",
    "free quests",
    "ücretsiz airdrop",
    "ücretsiz görev",
]

# Odulun henuz kesin olmadigini gosteren ifadeler
SPECULATIVE_TERMS = [
    "potential airdrop",
    "rumored airdrop",
    "unconfirmed",
    "speculative",
    "points only",
    "no token confirmed",
    "possible token",
    "may launch",
]

# Suresi dolmus kampanya ifadeleri
EXPIRED_TERMS = [
    "campaign ended",
    "airdrop ended",
    "claim closed",
    "registration closed",
    "event has ended",
    "campaign expired",
    "kampanya sona erdi",
    "başvurular kapandı",
]

AIR_DROP_TERMS = [
    "airdrop",
    "token rewards",
    "token giveaway",
    "learn and earn",
    "testnet rewards",
    "free crypto",
    "ücretsiz coin",
    "token dağıtımı",
]


def clean_text(value):
    """RSS metnindeki HTML etiketlerini temizler."""
    value = html.unescape(value or "")
    value = re.sub(r"<[^>]+>", " ", value)
    return re.sub(r"\s+", " ", value).strip()


def contains_any(text, terms):
    """Metinde listedeki ifadelerden biri var mi?"""
    return any(term in text for term in terms)


def parse_date(value):
    """RSS yayin tarihini ISO formatina cevirir."""
    if not value:
        return None

    try:
        dt = parsedate_to_datetime(value)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc).isoformat()
    except (ValueError, TypeError, IndexError):
        return None


def classify_campaign(title, description):
    """
    Haberi uc kategoriye ayirir.

    Kirmizi: Acik risk veya uygun olmayan kosul
    Sari: Insan tarafindan kontrol edilmeli
    Yesil: Yalnizca resmi sartlari ayrica dogrulanmis
           kampanyalara ayrilmistir.

    RSS haberlerinden otomatik yesil onay verilmez.
    """

    text = f"{title} {description}".lower()

    reasons = []

    if contains_any(text, EXPIRED_TERMS):
        reasons.append("Kampanyanin sona erdigi belirtiliyor")

    if contains_any(text, RISK_TERMS):
        reasons.append(
            "Para yatirma, staking veya riskli islem sarti olabilir"
        )

    if reasons:
        return {
            "category": "red",
            "category_tr": "Uygun degil",
            "reasons": reasons,
        }

    if contains_any(text, SPECULATIVE_TERMS):
        reasons.append(
            "Token odulu veya dagitim kesinlesmemis olabilir"
        )

    if contains_any(text, FREE_TERMS):
        reasons.append(
            "Ucretsiz katilim ifadesi var; resmi kosullar dogrulanmali"
        )
    else:
        reasons.append(
            "Ucretsiz katilim kosullari dogrulanmadi"
        )

    reasons.append(
        "Kampanya tarihi ve Turkiye uygunlugu kontrol edilmeli"
    )

    reasons.append(
        "Binance TR listeleme ve yatirma agi kontrol edilmeli"
    )

    return {
        "category": "yellow",
        "category_tr": "Incelenmeli",
        "reasons": reasons,
    }


def fetch_feed(url):
    """RSS kaynagindan haberleri alir."""

    parsed = urllib.parse.urlparse(url)

    if parsed.scheme != "https":
        print("HTTPS olmayan kaynak atlandi")
        return []

    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": "AirdropAvcisi/3.0 RSS Reader",
            "Accept": "application/rss+xml, application/xml, text/xml",
        },
    )

    with urllib.request.urlopen(
        request,
        timeout=TIMEOUT,
    ) as response:
        data = response.read(1_500_000)

    root = ET.fromstring(data)

    results = []

    for entry in root.findall(".//item")[:50]:

        title = clean_text(entry.findtext("title"))
        description = clean_text(
            entry.findtext("description")
        )

        link = (entry.findtext("link") or "").strip()
        published = parse_date(entry.findtext("pubDate"))

        combined = f"{title} {description}".lower()

        if not contains_any(combined, AIR_DROP_TERMS):
            continue

        if urllib.parse.urlparse(link).scheme != "https":
            continue

        classification = classify_campaign(
            title,
            description,
        )

        item = {
            "title": title[:200],
            "url": link,
            "source": parsed.hostname,
            "published": published,
            "description": description[:500],
            "category": classification["category"],
            "category_tr": classification["category_tr"],
            "reasons": classification["reasons"],
            "status": "Dogrulanmamis haber",
            "verified": False,
            "free_confirmed": False,
            "binance_tr_confirmed": False,
        }

        results.append(item)

    return results


def main():

    print("Airdrop Avcisi v3 baslatildi")

    if not SOURCES_FILE.exists():
        raise FileNotFoundError(
            "sources.json dosyasi bulunamadi"
        )

    config = json.loads(
        SOURCES_FILE.read_text(encoding="utf-8")
    )

    feeds = config.get("feeds", [])

    all_items = []

    for url in feeds:

        print("Kaynak taraniyor:", url)

        try:
            items = fetch_feed(url)
            all_items.extend(items)

            print("Bulunan haber:", len(items))

        except Exception as error:
            print(
                "Kaynak hatasi:",
                type(error).__name__,
                str(error)[:150],
            )

    # Tekrarlanan haberleri temizle
    unique = {}

    for item in all_items:
        unique[item["url"]] = item

    items = list(unique.values())

    # Yeni yayinlanan haberler once
    items.sort(
        key=lambda x: x["published"] or "",
        reverse=True,
    )

    items = items[:MAX_ITEMS]

    yellow = sum(
        1 for x in items if x["category"] == "yellow"
    )

    red = sum(
        1 for x in items if x["category"] == "red"
    )

    output = {
        "version": "3.0",
        "updated": datetime.now(
            timezone.utc
        ).isoformat(),
        "summary": {
            "total": len(items),
            "green": 0,
            "yellow": yellow,
            "red": red,
        },
        "items": items,
    }

    OUTPUT_FILE.write_text(
        json.dumps(
            output,
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    print("---------------------------")
    print("Tarama tamamlandi")
    print("Toplam haber:", len(items))
    print("Incelenecek:", yellow)
    print("Uygun olmayan:", red)
    print("Dogrulanmis ucretsiz:", 0)
    print("---------------------------")


if __name__ == "__main__":
    main()
