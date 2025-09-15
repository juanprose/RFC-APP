# core/ranking.py
from __future__ import annotations
from typing import Dict, Any, List, Tuple
import re
from datetime import datetime
from urllib.parse import urlparse
from core.policy import BANNED_TITLE_PATTERNS, BOMBA_REQUIRE_SIGNAL, BOMBA_ONLY_TOP_TIER

# --- Catalizadores (acciones) ---
_PAT_STOCK: List[Tuple[re.Pattern, Tuple[int, str]]] = [
    (re.compile(r"\b(fda|pdufa|clearance|fast\s*track|breakthrough)\b", re.I), (8,  "FDA")),
    (re.compile(r"\b(merger|acquisition|acquires?|buyout|takeover)\b", re.I),   (6,  "M&A")),
    (re.compile(r"\b(earnings|results|eps|revenue|guidance)\b", re.I),          (4,  "Earnings")),
    (re.compile(r"\b(upgrade|initiates?\s+coverage)\b", re.I),                  (4,  "Upgrade")),
    (re.compile(r"\b(downgrade)\b", re.I),                                      (-4, "Downgrade")),
    (re.compile(r"\b(price\s*target|pt)\b", re.I),                              (3,  "Price Target")),
    (re.compile(r"\b(partnership|agreement|deal|joint\s+venture|contract)\b", re.I), (3, "Partnership")),
    (re.compile(r"\b(trial|study|phase\s*[1i]|phase\s*2|phase\s*3|topline)\b", re.I), (3, "Clinical")),
    (re.compile(r"\b(ipo|listing|spin[-\s]?off)\b", re.I),                      (3,  "IPO/Listing")),
    (re.compile(r"\b(private\s+placement|atm\s+offering|shelf\s+registration)\b", re.I), (-2, "Financing")),
]

# --- Catalizadores (cripto) ---
_PAT_CRYPTO: List[Tuple[re.Pattern, Tuple[int, str]]] = [
    (re.compile(r"\b(listing|lists|listed)\b.*\b(binance|coinbase|okx|bybit|kraken)\b", re.I), (6, "C-Listing")),
    (re.compile(r"\b(mainnet|beta mainnet|testnet)\b", re.I),                                (4, "C-Mainnet")),
    (re.compile(r"\b(airdrop)\b", re.I),                                                     (4, "C-Airdrop")),
    (re.compile(r"\b(token\s*burn|burn\s*event)\b", re.I),                                   (3, "C-Burn")),
    (re.compile(r"\b(etf)\b.*\b(approve|approval|flows|inflow|outflow)\b", re.I),            (5, "C-ETF")),
    (re.compile(r"\b(halving)\b", re.I),                                                     (4, "C-Halving")),
    (re.compile(r"\b(partnership|integration|bridge)\b", re.I),                              (2, "C-Partner")),
]

_WIRE_DOMAINS = {"globenewswire.com", "businesswire.com"}
# Bonus/Penalización por dominio (acciones + cripto medios serios)
_DOMAIN_BONUS = {
    "reuters.com": 3, "cnbc.com": 2, "finance.yahoo.com": 1, "marketwatch.com": 1, "benzinga.com": 1,
    "coindesk.com": 2, "cointelegraph.com": 1, "theblock.co": 1, "decrypt.co": 1, "blockworks.co": 1,
}
_DOMAIN_PENALTY = {**{d: -2 for d in _WIRE_DOMAINS}}

_STOPWORDS = {"USA","CEO","ETF","EPS","FDA","USD","EU","GDP","AI","CAPEX","OPEX","ROSEN","LAW"}

def _domain(url: str) -> str:
    try:
        d = urlparse(url).netloc.lower()
        return d[4:] if d.startswith("www.") else d
    except Exception:
        return ""

def _parse_dt(s: str) -> datetime | None:
    if not s: return None
    for fmt in ("%Y-%m-%dT%H:%M:%SZ", "%Y-%m-%d %H:%M:%S", "%a, %d %b %Y %H:%M:%S %Z"):
        try: return datetime.strptime(s, fmt)
        except Exception: pass
    return None

# Tickeado estricto: $TSLA o (NASDAQ: TSLA)/(NYSE: ABC)
_RX_EXCH_TICK = re.compile(r"\b(?:NASDAQ|NYSE|AMEX|TSX|CSE|ASX):\s*([A-Z.\-]{1,6})\b")
_RX_DOLLAR    = re.compile(r"\$([A-Z]{1,6})\b")

def _extract_tickers(text: str) -> List[str]:
    if not text: return []
    t = text.replace("’", "'")
    cand = _RX_EXCH_TICK.findall(t) + _RX_DOLLAR.findall(t)
    out: List[str] = []
    for x in cand:
        x = x.upper()
        if x in _STOPWORDS: continue
        if not re.fullmatch(r"[A-Z.\-]{1,6}", x): continue
        if x not in out: out.append(x)
    return out[:4]

def _has_banned(title: str) -> bool:
    return any(rx.search(title) for rx in BANNED_TITLE_PATTERNS)

def score_item(it: Dict[str, Any]) -> Dict[str, Any]:
    title = (it.get("title") or it.get("titulo") or "").strip()
    url = (it.get("url") or it.get("link") or "").strip()

    score, tags = 0, []

    # Drop inmediato por spam legal
    if _has_banned(title):
        score = -999
    else:
        for rx, (w, tag) in _PAT_STOCK + _PAT_CRYPTO:
            if rx.search(title):
                score += w
                if tag not in tags: tags.append(tag)

    dom = _domain(url)
    score += _DOMAIN_BONUS.get(dom, 0) + _DOMAIN_PENALTY.get(dom, 0)
    tickers = _extract_tickers(title)

    out = dict(it)
    out["score"] = score
    out["tags"] = tags
    out["tickers"] = tickers
    out["source_domain"] = dom
    return out

def rank_items(items: List[Dict[str, Any]], top_n: int = 5) -> List[Dict[str, Any]]:
    enriched = [score_item(x) for x in items]

    # Reglas de elegibilidad
    filtered: List[Dict[str, Any]] = []
    for it in enriched:
        if it.get("score", 0) <= -900:
            continue  # spam legal
        has_signal = (it.get("tickers") or it.get("tags"))
        if BOMBA_REQUIRE_SIGNAL and not has_signal:
            continue
        if BOMBA_ONLY_TOP_TIER and it.get("source_domain") in _WIRE_DOMAINS:
            continue
        filtered.append(it)

    # Orden: score desc, luego fecha desc
    def key_fn(x: Dict[str, Any]):
        dt = _parse_dt(x.get("published_at", ""))
        return (x.get("score", 0), dt or datetime.min)
    filtered.sort(key=key_fn, reverse=True)

    # Diversidad: máx 1 wire y máx 2 por dominio
    out: List[Dict[str, Any]] = []
    wire_used = 0
    domain_counts: Dict[str, int] = {}
    for it in filtered:
        dom = it.get("source_domain") or _domain(it.get("url", ""))
        if dom in _WIRE_DOMAINS:
            if wire_used >= 1: continue
            wire_used += 1
        if domain_counts.get(dom, 0) >= 2:
            continue
        domain_counts[dom] = domain_counts.get(dom, 0) + 1
        out.append(it)
        if len(out) >= top_n: break
    return out
