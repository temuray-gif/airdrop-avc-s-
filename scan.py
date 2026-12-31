"""Airdrop Avcisi v5: RSS discovery + cautious official-page checks.
No wallet access, no transactions, no automated claim or financial guarantees.
Optional official_sources.json maps a campaign keyword to its manually reviewed HTTPS URL.
"""
import html
import json
import pathlib
import re
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from difflib import SequenceMatcher
from email.utils import parsedate_to_datetime
from html.parser import HTMLParser

ROOT = pathlib.Path(__file__).resolve().parent
FEEDS = ROOT / 'sources.json'
OFFICIAL = ROOT / 'official_sources.json'
OUTPUT = ROOT / 'feed.json'
MAX_ITEMS = 100
MAX_AGE_DAYS = 60

GUIDES = ('best airdrops', 'top airdrops', 'upcoming airdrops', 'airdrop guide', 'airdrop list', 'how to claim', 'airdrop calendar', 'airdrops to watch', 'en iyi airdrop', 'airdrop rehberi')
KEYWORDS = ('airdrop', 'token rewards', 'token giveaway', 'free crypto', 'learn and earn', 'testnet rewards', 'token distribution', 'ücretsiz coin')
RISK = ('minimum deposit', 'deposit required', 'net deposit', 'transfer at least', 'deposit at least', 'fund your account', 'trading volume', 'futures trading', 'perpetual trading', 'margin trading', 'leverage', 'staking required', 'stake to earn', 'provide liquidity', 'purchase required', 'buy to qualify', 'para yatır', 'vadeli işlem', 'kaldıraçlı işlem')
FREE = ('no deposit required', 'without investment', 'zero cost', 'free quests', 'free testnet', 'daily check-in', 'social tasks', 'ücretsiz katılım', 'para yatırmadan')
POINTS = ('earn points', 'points campaign', 'reward points', 'xp rewards', 'puan kazan', 'points program')
EXPIRED = ('campaign ended', 'airdrop ended', 'claim closed', 'registration closed', 'event has ended', 'kampanya sona erdi')


class TextExtractor(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []
        self.skip = 0
    def handle_starttag(self, tag, attrs):
        if tag in ('script', 'style', 'noscript'):
            self.skip += 1
    def handle_endtag(self, tag):
        if tag in ('script', 'style', 'noscript') and self.skip:
            self.skip -= 1
    def handle_data(self, data):
        if not self.skip:
            self.parts.append(data)


def clean(value):
    return re.sub(r'\s+', ' ', html.unescape(value or '')).strip()


def get(url, max_bytes=1_500_000):
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme != 'https' or not parsed.hostname:
        raise ValueError('Only HTTPS URLs allowed')
    req = urllib.request.Request(url, headers={'User-Agent': 'AirdropAvcisi/5.0 (read-only research)'})
    with urllib.request.urlopen(req, timeout=18) as response:
        final = urllib.parse.urlparse(response.geturl())
        if final.scheme != 'https':
            raise ValueError('Unsafe redirect')
        return response.read(max_bytes)


def date_iso(value):
    try:
        if not value:
            return None
        dt = parsedate_to_datetime(value)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc).isoformat()
    except (ValueError, TypeError, IndexError):
        return None


def norm(title):
    return re.sub(r'\s+', ' ', re.sub(r'[^a-z0-9çğıöşü ]', ' ', title.lower())).strip()


def same(a, b):
    return bool(norm(a) and norm(b) and SequenceMatcher(None, norm(a), norm(b)).ratio() > 0.90)


def read_official_config():
    if not OFFICIAL.exists():
        return []
    data = json.loads(OFFICIAL.read_text(encoding='utf-8'))
    return data if isinstance(data, list) else []


def official_for(title, entries):
    # Explicit human-curated mappings only. Never guess an official URL from a headline.
    for entry in entries:
        if not isinstance(entry, dict):
            continue
        keyword = str(entry.get('keyword', '')).strip().lower()
        url = str(entry.get('url', '')).strip()
        if len(keyword) >= 5 and keyword in title.lower() and urllib.parse.urlparse(url).scheme == 'https':
            return url
    return None


def official_evidence(url):
    try:
        raw = get(url, 800_000)
        extractor = TextExtractor()
        extractor.feed(raw.decode('utf-8', errors='replace'))
        text = clean(' '.join(extractor.parts)).lower()[:100_000]
        return {'readable': bool(text), 'risk': [t for t in RISK if t in text],
                'free': [t for t in FREE if t in text], 'points': [t for t in POINTS if t in text],
                'expired': [t for t in EXPIRED if t in text]}
    except Exception as exc:
        return {'readable': False, 'error': type(exc).__name__}


def classify(title, desc, published, official_url, evidence):
    text = (title + ' ' + desc).lower()
    reasons = []
    if any(term in title.lower() for term in GUIDES):
        return 'guide', ['Genel rehber; tek bir kampanya degil']
    if evidence and evidence.get('readable') and evidence.get('risk'):
        return 'red', ['Resmi sayfa metninde sermaye veya riskli islem ifadesi: ' + ', '.join(evidence['risk'][:4])]
    if evidence and evidence.get('readable') and evidence.get('expired'):
        return 'red', ['Resmi sayfada kapanis ifadesi bulundu; tarihi ayrica kontrol et']
    if any(term in text for term in RISK):
        return 'red', ['Haber metninde para veya riskli islem ifadesi bulundu']
    if any(term in text for term in EXPIRED):
        return 'red', ['Haber metninde kapanis ifadesi bulundu']
    if published:
        try:
            if datetime.fromisoformat(published) < datetime.now(timezone.utc) - timedelta(days=MAX_AGE_DAYS):
                return 'red', ['Haber 60 gunden eski; kampanya bitmis olabilir']
        except ValueError:
            pass
    if not official_url:
        reasons.append('Resmi kampanya baglantisi bulunmadi; manuel kontrol gerekli')
    elif not evidence or not evidence.get('readable'):
        reasons.append('Resmi sayfa okunamadi; manuel kontrol gerekli')
    else:
        reasons.append('Resmi sayfa tarandi, ancak tum kosullar dogrulanmadi')
        if evidence.get('free'):
            reasons.append('Ucretsiz katilim ifadesi bulundu; tum kosullari kontrol et')
        if evidence.get('points'):
            reasons.append('Puan odulu, satilabilir token garantisi degildir')
    reasons.extend(['Turkiye uygunlugu dogrulanmadi', 'Binance TR listelenmesi ve yatirma agi dogrulanmadi'])
    return 'yellow', reasons


def scan_feed(url, official_entries, cache):
    root = ET.fromstring(get(url))
    results = []
    for item in root.findall('.//item')[:50]:
        title = clean(item.findtext('title'))
        desc = clean(re.sub(r'<[^>]+>', ' ', item.findtext('description') or ''))
        link = clean(item.findtext('link'))
        if not any(t in (title + ' ' + desc).lower() for t in KEYWORDS):
            continue
        if urllib.parse.urlparse(link).scheme != 'https':
            continue
        published = date_iso(item.findtext('pubDate'))
        official_url = official_for(title, official_entries)
        evidence = None
        if official_url and not any(t in title.lower() for t in GUIDES):
            if official_url not in cache:
                cache[official_url] = official_evidence(official_url)
            evidence = cache[official_url]
        category, reasons = classify(title, desc, published, official_url, evidence)
        results.append({'title': title[:200], 'url': link, 'source': urllib.parse.urlparse(url).hostname,
                        'published': published, 'description': desc[:500], 'category': category,
                        'category_tr': {'guide': 'Genel rehber', 'red': 'Uygun degil', 'yellow': 'Incelenmeli'}[category],
                        'reasons': reasons, 'status': 'Dogrulanmamis', 'official_url': official_url,
                        'official_page_readable': bool(evidence and evidence.get('readable')),
                        'verified': False, 'free_confirmed': False, 'binance_tr_confirmed': False})
    return results


def main():
    config = json.loads((ROOT / 'sources.json').read_text(encoding='utf-8'))
    feeds = config.get('feeds', [])
    if not isinstance(feeds, list) or not feeds:
        raise ValueError('sources.json feeds listesi bos')
    official_entries = read_official_config()
    cache, all_items, successes = {}, [], 0
    for url in feeds:
        try:
            batch = scan_feed(url, official_entries, cache)
            all_items.extend(batch)
            successes += 1
            print('Kaynak:', url, 'Haber:', len(batch))
        except Exception as exc:
            print('Kaynak hatasi:', url, type(exc).__name__, str(exc)[:120])
    if successes == 0:
        raise RuntimeError('Tum RSS kaynaklari basarisiz; onceki feed.json korunuyor')
    all_items.sort(key=lambda x: x['published'] or '', reverse=True)
    unique, urls = [], set()
    for item in all_items:
        if item['url'] in urls or any(same(item['title'], old['title']) for old in unique):
            continue
        unique.append(item)
        urls.add(item['url'])
        if len(unique) >= MAX_ITEMS:
            break
    counts = {k: sum(x['category'] == k for x in unique) for k in ('green', 'yellow', 'red', 'guide')}
    result = {'version': '5.0', 'updated': datetime.now(timezone.utc).isoformat(),
              'summary': {'total': len(unique), **counts}, 'items': unique}
    OUTPUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    print('Tarama tamamlandi:', result['summary'])


if __name__ == '__main__':
    main()
