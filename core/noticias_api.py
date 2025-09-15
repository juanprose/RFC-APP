from __future__ import annotations
from typing import Any, Dict, Iterable, List, Optional, Tuple
from datetime import datetime, timedelta, timezone
from urllib.parse import urlparse
import os, re
import httpx

from config import (
    NEWSAPI_KEY, GNEWS_KEY, MARKETAUX_KEY, NEWSDATA_IO_KEY,
    MAX_NOTICIAS_POR_FUENTE,
)
from core.policy import (
    BANNED_TITLE_PATTERNS, NON_US_TITLE_PATTERNS,
    BOMBA_BLOCK_PRESALE, BOMBA_EXCLUDE_NON_US,
)

# -------- Allowlist (acciones + cripto serios) --------
ALLOW_DOMAINS = {
    # Acciones / finanzas
    "reuters.com", "apnews.com", "bloomberg.com", "marketwatch.com",
    "finance.yahoo.com", "seekingalpha.com", "investorplace.com",
    "globenewswire.com", "businesswire.com", "cnbc.com", "ft.com",
    "wsj.com", "benzinga.com", "themotleyfool.com", "nasdaq.com",
    # Cripto
    "coindesk.com", "cointelegraph.com", "theblock.co", "decrypt.co", "blockworks.co",
}

SOURCE_BY_DOMAIN = {
    "finance.yahoo.com": "Yahoo Finance",
    "globenewswire.com": "GlobeNewswire",
    "businesswire.com": "Business Wire",
    "marketwatch.com": "MarketWatch",
    "cnbc.com": "CNBC",
    "ft.com": "Financial Times",
    "wsj.com": "Wall Street Journal",
    "benzinga.com": "Benzinga",
    "nasdaq.com": "Nasdaq",
    "reuters.com": "Reuters",
    "apnews.com": "AP News",
    "bloomberg.com": "Bloomberg",
    "seekingalpha.com": "Seeking Alpha",
    "investorplace.com": "InvestorPlace",
    "themotleyfool.com": "The Motley Fool",
    "coindesk.com": "CoinDesk",
    "cointelegraph.com": "CoinTelegraph",
    "theblock.co": "The Block",
    "decrypt.co": "Decrypt",
    "blockworks.co": "Blockworks",
}

# -------- Flags auto-mute providers --------
_DISABLE_GNEWS = bool(os.getenv("NEWS_DISABLE_GNEWS", "").strip())
_DISABLE_NEWSDATA = bool(os.getenv("NEWS_DISABLE_NEWSDATA", "").strip())
_WARN_ONCE: Dict[str, bool] = {"gnews": False, "newsdata": False}

def _domain(url: str) -> str:
    try:
        d = urlparse(url).netloc.lower()
        return d[4:] if d.startswith("www.") else d
    except Exception:
        return ""

def _is_allowed(url: str) -> bool:
    return _domain(url) in ALLOW_DOMAINS

def _http_get2(url: str, params: Dict[str, Any] | None = None, headers: Dict[str, str] | None = None) -> Tuple[Dict[str, Any], int]:
    try:
        with httpx.Client(timeout=15) as cli:
            r = cli.get(url, params=params, headers=headers)
            code = r.status_code
            if code == 200:
                return r.json(), code
            return {}, code
    except Exception:
        return {}, -1

def _normalize_item(title: str, url: str, source: str, published: str, motivo: str = "Catalizador potencial") -> Dict[str, Any]:
    url = (url or "").strip()
    dom = _domain(url)
    pretty_source = SOURCE_BY_DOMAIN.get(dom, (source or "").strip())
    return {
        "title": (title or "Sin título").strip(),
        "url": url,
        "source": pretty_source,
        "published_at": (published or "").strip(),
        "motivo": motivo,
    }

def _parse_dt(s: str) -> Optional[datetime]:
    if not s: return None
    for fmt in ("%Y-%m-%dT%H:%M:%SZ", "%Y-%m-%d %H:%M:%S", "%a, %d %b %Y %H:%M:%S %Z"):
        try: return datetime.strptime(s, fmt)
        except Exception: pass
    return None

def _dedupe_sort(items: List[Dict[str, Any]], limit: int) -> List[Dict[str, Any]]:
    seen = set(); out: List[Dict[str, Any]] = []
    # Recencia: últimos 48h
    now = datetime.now(timezone.utc)
    for it in items:
        url = it.get("url") or ""
        if not url or not _is_allowed(url): 
            continue
        dt = _parse_dt(it.get("published_at", ""))
        if dt and (now - dt.replace(tzinfo=timezone.utc)).total_seconds() > 48*3600:
            continue
        key = url.strip().lower()
        if key in seen: 
            continue
        seen.add(key)
        out.append(it)

    def key_fn(x: Dict[str, Any]):
        dt = _parse_dt(x.get("published_at", ""))
        return (dt is None, dt or datetime.min)
    out.sort(key=key_fn, reverse=True)
    return out[:limit]

# -------- Relevancia: ticker o catalizador en TÍTULO --------
_RX_EXCH_TICK = re.compile(r"\b(?:NASDAQ|NYSE|AMEX|TSX|CSE|ASX):\s*([A-Z.\-]{1,6})\b")
_RX_DOLLAR    = re.compile(r"\$([A-Z]{1,6})\b")
_CATALYST_WORDS = {
    # stocks
    "fda","pdufa","clearance","fast track","breakthrough",
    "merger","acquisition","buyout","takeover",
    "earnings","results","eps","revenue","guidance",
    "upgrade","downgrade","price target","ipo","spin-off","trial","phase 2","phase 3","topline","contract","partnership",
    # crypto
    "listing","mainnet","airdrop","token burn","etf","halving","integration","bridge",
}

def _has_ticker(title: str) -> bool:
    t = title or ""
    return bool(_RX_EXCH_TICK.search(t) or _RX_DOLLAR.search(t))

def _has_catalyst(title: str) -> bool:
    t = (title or "").lower()
    return any(w in t for w in _CATALYST_WORDS)

def _title_ok(title: str) -> bool:
    if not title: 
        return False
    # spam legal
    if any(rx.search(title) for rx in BANNED_TITLE_PATTERNS):
        return False
    # presale cripto promo
    if BOMBA_BLOCK_PRESALE and re.search(r"\bpre[-\s]?sale|presale\b", title, re.I):
        return False
    # excluir exchanges no-US si el flag está activo
    if BOMBA_EXCLUDE_NON_US and any(rx.search(title) for rx in NON_US_TITLE_PATTERNS):
        return False
    # señal mínima: ticker en título o catalizador en título
    return _has_ticker(title) or _has_catalyst(title)

# -------- Queries --------
def _q_stock() -> str:
    cats = ["FDA","merger","acquisition","earnings","upgrade","trial","price target","IPO"]
    ctx = ["stock","shares","analyst","NASDAQ","NYSE"]
    return f"( {' OR '.join(cats)} ) AND ( {' OR '.join(ctx)} )"

def _q_crypto() -> str:
    cats = ["listing","mainnet","airdrop","token burn","ETF","halving","partnership"]
    ctx  = ["crypto","token","blockchain","coin","exchange"]
    return f"( {' OR '.join(cats)} ) AND ( {' OR '.join(ctx)} )"

# -------- Providers --------
def _fetch_newsapi() -> List[Dict[str, Any]]:
    if not NEWSAPI_KEY: return []
    out: List[Dict[str, Any]] = []
    since = (datetime.utcnow() - timedelta(days=2)).isoformat(timespec="seconds") + "Z"
    for q in (_q_stock(), _q_crypto()):
        for lang in ("en","es"):
            data, _ = _http_get2(
                "https://newsapi.org/v2/everything",
                params={
                    "q": q, "language": lang,
                    "pageSize": max(5, min(25, MAX_NOTICIAS_POR_FUENTE)),
                    "sortBy": "publishedAt",
                    "from": since,
                    "apiKey": NEWSAPI_KEY,
                }
            )
            for a in data.get("articles", []):
                title = a.get("title") or ""
                if not _title_ok(title): 
                    continue
                out.append(_normalize_item(
                    title, a.get("url") or "",
                    (a.get("source", {}) or {}).get("name") or "NewsAPI",
                    a.get("publishedAt") or "",
                ))
    return out

def _fetch_marketaux() -> List[Dict[str, Any]]:
    if not MARKETAUX_KEY: return []
    out: List[Dict[str, Any]] = []
    for q in (_q_stock(), _q_crypto()):
        data, _ = _http_get2(
            "https://api.marketaux.com/v1/news/all",
            params={
                "api_token": MARKETAUX_KEY, "language": "en",
                "limit": max(5, min(25, MAX_NOTICIAS_POR_FUENTE)),
                "filter_entities": "true", "query": q,
            }
        )
        for a in data.get("data", []):
            title = a.get("title") or ""
            if not _title_ok(title): 
                continue
            out.append(_normalize_item(
                title, a.get("url") or "",
                a.get("source") or "Marketaux",
                a.get("published_at") or "",
            ))
    return out

def _fetch_gnews() -> List[Dict[str, Any]]:
    global _DISABLE_GNEWS
    if _DISABLE_GNEWS or not GNEWS_KEY: return []
    q = "FDA OR merger OR acquisition OR earnings OR upgrade OR trial OR listing OR mainnet OR airdrop OR ETF OR halving"
    data, code = _http_get2(
        "https://gnews.io/api/v4/search",
        params={"q": q, "lang": "en", "max": max(5, min(25, MAX_NOTICIAS_POR_FUENTE)),
                "token": GNEWS_KEY, "sortby": "publishedAt", "topic": "business"}
    )
    if code == 403:
        _DISABLE_GNEWS = True
        if not _WARN_ONCE["gnews"]:
            print("ℹ️ GNews deshabilitado (403).")
            _WARN_ONCE["gnews"] = True
        return []
    out: List[Dict[str, Any]] = []
    for a in data.get("articles", []):
        title = a.get("title") or ""
        if not _title_ok(title): 
            continue
        out.append(_normalize_item(
            title, a.get("url") or "",
            (a.get("source", {}) or {}).get("name") or "GNews",
            a.get("publishedAt") or "",
        ))
    return out

def _fetch_newsdata() -> List[Dict[str, Any]]:
    global _DISABLE_NEWSDATA
    if _DISABLE_NEWSDATA or not NEWSDATA_IO_KEY: return []

    def _call(q: str) -> Tuple[List[Dict[str, Any]], int]:
        data, code = _http_get2(
            "https://newsdata.io/api/1/news",
            params={"apikey": NEWSDATA_IO_KEY, "q": q, "language": "en"}
        )
        out: List[Dict[str, Any]] = []
        for a in data.get("results", []):
            title = a.get("title") or ""
            if not _title_ok(title): 
                continue
            out.append(_normalize_item(
                title, a.get("link") or "",
                a.get("source_id") or "NewsData",
                a.get("pubDate") or "",
            ))
        return out, code

    base_q = "FDA OR merger OR acquisition OR earnings OR upgrade OR trial OR listing OR mainnet OR airdrop OR ETF OR halving"
    out, code = _call(base_q)
    if code == 200:
        return out

    if code == 422:
        results: List[Dict[str, Any]] = []
        for t in ["FDA","merger","earnings","upgrade","trial","listing","mainnet","airdrop","ETF","halving"]:
            tmp, c2 = _call(t)
            if c2 == 200:
                results += tmp
        if results:
            return results
        _DISABLE_NEWSDATA = True
        if not _WARN_ONCE["newsdata"]:
            print("ℹ️ NewsData deshabilitado (422 persistente).")
            _WARN_ONCE["newsdata"] = True
        return []

    _DISABLE_NEWSDATA = True
    if not _WARN_ONCE["newsdata"]:
        print(f"ℹ️ NewsData deshabilitado (HTTP {code}).")
        _WARN_ONCE["newsdata"] = True
    return []

def buscar_en_noticias(_: Iterable[str]) -> List[Dict[str, Any]]:
    resultados: List[Dict[str, Any]] = []
    resultados += _fetch_newsapi()
    resultados += _fetch_marketaux()
    resultados += _fetch_gnews()
    resultados += _fetch_newsdata()
    limite_total = max(5, min(40, MAX_NOTICIAS_POR_FUENTE * 2))
    return _dedupe_sort(resultados, limite_total)
