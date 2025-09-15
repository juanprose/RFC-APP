from typing import Iterable, List, Dict, Any
import httpx
from httpx import HTTPStatusError
from config import TWITTER_BEARER_TOKEN

MAX_RESULTS_TOTAL = 6
CHUNK_MAX_TERMS = 4
CHUNK_MAX_LEN = 120

def _clean_terms(terms: Iterable[str]) -> List[str]:
    out: List[str] = []
    for t in terms:
        s = str(t or "").strip()
        if not s:
            continue
        if len(s) > 40:
            continue
        if " " in s:
            s = f"\"{s}\""
        out.append(s)
    return out[:12] or ["stocks"]

def _build_chunks(terms: List[str]) -> List[str]:
    chunks: List[str] = []
    cur: List[str] = []
    length = 0
    for term in terms:
        add_len = (len(" OR ") if cur else 0) + len(term)
        if len(cur) >= CHUNK_MAX_TERMS or (length + add_len) > CHUNK_MAX_LEN:
            if cur:
                chunks.append(" OR ".join(cur))
            cur = [term]; length = len(term)
        else:
            cur.append(term); length += add_len
    if cur:
        chunks.append(" OR ".join(cur))
    return chunks[:2]

def _search_chunk(query: str) -> List[Dict[str, Any]]:
    url = "https://api.twitter.com/2/tweets/search/recent"
    params = {
        "query": query,
        "max_results": 10,
        "tweet.fields": "created_at,lang,author_id",
    }
    headers = {"Authorization": f"Bearer {TWITTER_BEARER_TOKEN}"}
    try:
        r = httpx.get(url, params=params, headers=headers, timeout=12)
        r.raise_for_status()
        data = r.json()
        out: List[Dict[str, Any]] = []
        for t in data.get("data", []):
            text = (t.get("text") or "").replace("\n", " ").strip()
            if text.lower().startswith("rt @"):
                continue  # filtrar RTs
            out.append({
                "title": text[:140],
                "url": f"https://twitter.com/i/web/status/{t['id']}",
                "source": "Twitter",
                "motivo": "Mención en X/Twitter",
            })
        return out
    except HTTPStatusError as e:
        if e.response.status_code == 429:
            print(f"ℹ️ twitter_api: rate limit (429) en query '{query}'. Saltando Twitter por ahora.")
            return []
        print(f"⚠️ twitter_api {e.response.status_code} en query '{query}': {e}")
        return []
    except Exception as e:
        print(f"⚠️ twitter_api error con query '{query}': {e}")
        return []

def buscar_en_twitter(terms: Iterable[str]) -> List[Dict[str, Any]]:
    if not TWITTER_BEARER_TOKEN:
        print("⚠️ twitter_scraper: sin TWITTER_BEARER_TOKEN, devolviendo vacío.")
        return []
    terms_list = _clean_terms(terms if isinstance(terms, list) else [terms])
    resultados: List[Dict[str, Any]] = []
    for q in _build_chunks(terms_list):
        resultados += _search_chunk(q)
        if len(resultados) >= MAX_RESULTS_TOTAL:
            break
    return resultados[:MAX_RESULTS_TOTAL]
