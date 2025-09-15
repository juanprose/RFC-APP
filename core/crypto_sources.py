# core/crypto_sources.py
# Fuente principal: CoinGecko (no requiere API key)
# - Trending: coins con mayor tracción social (buen proxy de "bomba")
# - Precio: markets endpoint para traer precio en USD

from datetime import datetime, timezone
from typing import List, Dict, Any
import requests
import time

COINGECKO = "https://api.coingecko.com/api/v3"

def _now_utc():
    return datetime.now(timezone.utc)

def fetch_coingecko_trending(max_items: int = 7) -> List[Dict[str, Any]]:
    """
    Devuelve una lista normalizada:
    { title, description, url, source, published_at, lang, symbol, price: {symbol, price, currency} , type }
    """
    out = []
    try:
        r = requests.get(f"{COINGECKO}/search/trending", timeout=10)
        r.raise_for_status()
        data = r.json()
    except Exception:
        return out  # fallá silencioso, Bomba decidirá si mostrar algo o no

    coins = (data or {}).get("coins") or []
    coins = coins[:max_items]

    # juntamos ids para pedir precios en una sola llamada
    ids = [c["item"]["id"] for c in coins if c.get("item") and c["item"].get("id")]
    prices = {}
    if ids:
        try:
            # batch markets
            r2 = requests.get(
                f"{COINGECKO}/coins/markets",
                params={"vs_currency": "usd", "ids": ",".join(ids)},
                timeout=10,
            )
            r2.raise_for_status()
            for it in r2.json() or []:
                prices[it["id"]] = {
                    "symbol": (it.get("symbol") or "").upper(),
                    "price": float(it.get("current_price") or 0.0),
                    "currency": "USD",
                }
        except Exception:
            pass
        time.sleep(0.8)  # leve respiro contra rate-limit

    for c in coins:
        item = c.get("item") or {}
        cid = item.get("id")
        symbol = (item.get("symbol") or "").upper()
        name = item.get("name") or symbol
        score = item.get("score")
        price_info = prices.get(cid, {"symbol": symbol, "price": None, "currency": "USD"})
        out.append({
            "title": f"{name} ($"+symbol+") en tendencia en CoinGecko",
            "description": f"Trending rank #{score} en CoinGecko (señal social).",
            "url": f"https://www.coingecko.com/en/coins/{cid}",
            "source": "CoinGecko Trending",
            "published_at": _now_utc(),
            "lang": "en",
            "symbol": symbol,
            "price": price_info,
            "type": "Cripto",
            # “why” se setea más adelante, pero dejamos un valor base
            "why": "Trending social fuerte (CoinGecko). Potencial de movimiento en 24–48h.",
            "catalysts": [{"label": "Social Trending", "score": 0.6}],
        })
    return out
