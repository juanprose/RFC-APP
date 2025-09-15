from typing import Iterable, List, Dict, Any
import httpx
from config import REDDIT_USER_AGENT

def buscar_en_reddit(terms: Iterable[str]) -> List[Dict[str, Any]]:
    """
    Búsqueda rápida en Reddit usando el endpoint público /search.json.
    No requiere credenciales; usa un User-Agent válido y timeout corto para evitar cuelgues.
    Devuelve una lista de dicts: title, url, source, motivo.
    """
    try:
        q = " OR ".join(terms) if isinstance(terms, list) else str(terms)
        q = (q or "stocks").strip()
        headers = {"User-Agent": REDDIT_USER_AGENT or "RunningBot/0.1 by juan"}
        params = {"q": q, "limit": 10, "sort": "new", "t": "day"}

        with httpx.Client(timeout=8, headers=headers) as cli:
            r = cli.get("https://www.reddit.com/search.json", params=params)
            r.raise_for_status()
            data = r.json()

        out: List[Dict[str, Any]] = []
        for child in (data.get("data") or {}).get("children", []):
            post = child.get("data", {}) or {}
            title = (post.get("title") or "").strip()
            permalink = post.get("permalink") or ""
            url = f"https://www.reddit.com{permalink}" if permalink else (post.get("url") or "")
            if not title or not url:
                continue
            out.append({
                "title": title,
                "url": url,
                "source": "Reddit",
                "motivo": "Mención reciente en Reddit",
            })
        return out
    except Exception as e:
        print(f"⚠️ reddit_scraper error: {e}")
        return []
