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


# ==========================================
# AIRDROP AVCISI V4
# ==========================================

ROOT = pathlib.Path(__file__).resolve().parent

SOURCES_FILE = ROOT / "sources.json"
OUTPUT_FILE = ROOT / "feed.json"

MAX_ITEMS = 100
MAX_FEED_ITEMS = 50
MAX_NEWS_AGE_DAYS = 60

TIMEOUT = 20
DUPLICATE_THRESHOLD = 0.88


# ==========================================
# ANAHTAR KELIMELER
# ==========================================

AIRDROP_TERMS = [
    "airdrop",
    "token giveaway",
    "token rewards",
    "free crypto",
    "learn and earn",
    "testnet rewards",
    "community rewards",
    "token distribution",
    "ücretsiz coin",
    "ücretsiz airdrop",
    "token dağıtımı",
]

GUIDE_TERMS = [
    "best airdrops",
    "top airdrops",
    "upcoming airdrops",
    "airdrop guide",
    "airdrop list",
    "how to claim",
    "airdrop explained",
    "best crypto airdrops",
    "top upcoming",
    "airdrop calendar",
    "airdrops to watch",
    "en iyi airdrop",
    "airdrop rehberi",
    "airdrop listesi",
]

RISK_TERMS = [
    "futures trading",
    "futures volume",
    "margin trading",
    "leveraged trading",
    "leverage",
    "trading volume",
    "minimum deposit",
    "deposit required",
    "net deposit",
    "staking required",
    "stake to earn",
    "buy to qualify",
    "purchase required",
    "perpetual trading",
    "provide liquidity",
    "liquidity provision",
    "vadeli işlem",
    "kaldıraçlı işlem",
    "para yatırma",
    "satın alma şartı",
    "likidite sağlama",
]

FREE_TERMS = [
    "free airdrop",
    "free testnet",
    "free quests",
    "free mint",
    "no deposit required",
    "without investment",
    "zero cost",
    "social tasks",
    "daily check-in",
    "community tasks",
    "learn and earn",
    "ücretsiz görev",
    "ücretsiz katılım",
    "para yatırmadan",
]

POINTS_TERMS = [
    "points campaign",
    "earn points",
    "reward points",
    "xp rewards",
    "loyalty points",
    "points program",
    "puan kazan",
    "puan sistemi",
]

SPECULATIVE_TERMS = [
    "potential airdrop",
    "rumored airdrop",
    "unconfirmed",
    "speculative",
    "possible token",
    "may launch",
    "no token confirmed",
    "token not confirmed",
]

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


# ==========================================
# METIN ISLEME
# ==========================================

def clean_text(value):

    value = html.unescape(value or "")

    value = re.sub(
        r"<[^>]+>",
        " ",
        value
    )

    return re.sub(
        r"\s+",
        " ",
        value
    ).strip()


def contains_any(text, terms):

    return any(
        term in text
        for term in terms
    )


def normalize_title(title):

    title = title.lower()

    title = re.sub(
        r"[^a-z0-9çğıöşü\s]",
        " ",
        title
    )

    title = re.sub(
        r"\b(2025|2026|2027|crypto|cryptocurrency)\b",
        " ",
        title
    )

    return re.sub(
        r"\s+",
        " ",
        title
    ).strip()


def
