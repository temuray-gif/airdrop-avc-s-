"""
Airdrop Avcisi v8
wallet_monitor.py

EVM cüzdanlarının yerel coin bakiyelerini izler.

Güvenlik:
- Özel anahtar istemez.
- Kurtarma kelimesi istemez.
- Cüzdan imzası oluşturmaz.
- Token transferi yapmaz.
- Yalnızca okunabilir JSON-RPC çağrıları kullanır.
"""

import os
import json
import pathlib
import urllib.request
import urllib.parse
from datetime import datetime, timezone
from decimal import Decimal


ROOT = pathlib.Path(__file__).resolve().parent

OUTPUT_FILE = ROOT / "wallet_balances.json"

# Cüzdan adresini GitHub'daki herkese açık koda
# yazmak yerine GitHub Actions değişkeninden alacağız.
WALLET_ADDRESS = os.getenv("EVM_WALLET_ADDRESS", "").strip()

# RPC bağlantısı da ortam değişkeninden alınır.
RPC_URL = os.getenv("EVM_RPC_URL", "").strip()

# Örnek ağ: Ethereum.
# Başka ağlarda doğru RPC ve sembol kullanılmalı.
NETWORK = os.getenv("EVM_NETWORK", "Ethereum")
SYMBOL = os.getenv("EVM_SYMBOL", "ETH")

EXPECTED_CHAIN_ID = os.getenv("EVM_CHAIN_ID", "1")

TIMEOUT = 20


def validate_config():
    """Gerekli ayarları kontrol eder."""

    if not (
        WALLET_ADDRESS.startswith("0x")
        and len(WALLET_ADDRESS) == 42
        and all(
            char in "0123456789abcdefABCDEF"
            for char in WALLET_ADDRESS[2:]
        )
    ):
        raise ValueError(
            "Gecerli bir EVM_WALLET_ADDRESS tanimlanmali"
        )
