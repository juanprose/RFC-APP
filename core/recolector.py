from typing import Any, Dict, Iterable, List
from core.keywords import ALL_KEYWORDS
from core.reddit_scraper import buscar_en_reddit
from core.twitter_scraper import buscar_en_twitter

# noticias_api puede no existir o fallar; toleramos eso
try:
    from core.noticias_api import buscar_en_noticias
except Exception:
    def buscar_en_noticias(terms: Iterable[str]) -> List[Dict[str, Any]]:
        print("⚠️ noticias_api no disponible. Devolviendo vacío.")
        return []

def _to_list(x: Any) -> List[Any]:
    if x is None:
        return []
    return x if isinstance(x, list) else [x]

def _safe_str(x: Any) -> str:
    return x if isinstance(x, str) else ""

def _key(it: Dict[str, Any]) -> str:
    """Clave para deduplicar: prioriza URL; si no hay, usa (título + fuente)."""
    url = _safe_str(it.get("url") or it.get("link")).strip().lower()
    if url:
        return f"url|{url}"
    t = _safe_str(it.get("title") or it.get("titulo")).strip().lower()
    s = _safe_str(it.get("source") or it.get("fuente")).strip().lower()
    return f"ts|{t}|{s}"

def _dedupe(items: Iterable[Dict[str, Any]]) -> List[Dict[str, Any]]:
    seen = set()
    out: List[Dict[str, Any]] = []
    for it in items:
        k = _key(it)
        if k in seen:
            continue
        seen.add(k)
        out.append(it)
    return out

def recolectar_oportunidades(
    max_items: int = 3,
    terms: Iterable[str] | None = None
) -> List[Dict[str, Any]]:
    """
    Recolecta oportunidades desde Reddit, Twitter/X y fuentes de noticias.
    Devuelve una lista *deduplicada* de dicts con al menos:
      - title/titulo, url/link, source/fuente, (opcional) motivo
    """
    terms_list = list(terms) if terms else list(ALL_KEYWORDS)
    resultados: List[Dict[str, Any]] = []

    print("🔎 Buscando en Reddit...")
    try:
        r = buscar_en_reddit(terms_list)
    except TypeError:
        r = buscar_en_reddit(" OR ".join(terms_list))
    resultados += _to_list(r)

    print("🔎 Buscando en Twitter...")
    try:
        r = buscar_en_twitter(terms_list)
    except TypeError:
        r = buscar_en_twitter(" OR ".join(terms_list))
    resultados += _to_list(r)

    print("📰 Buscando en noticias...")
    try:
        r = buscar_en_noticias(terms_list)
    except TypeError:
        r = buscar_en_noticias(" OR ".join(terms_list))
    resultados += _to_list(r)

    unicos = _dedupe(resultados)

    if isinstance(max_items, int) and max_items > 0:
        unicos = unicos[:max_items]

    print(f"✅ Total de oportunidades: {len(unicos)}")
    return unicos
# core/recolector.py (AGREGAR ESTE BLOQUE)
from typing import List, Dict, Any
from .crypto_sources import fetch_coingecko_trending
from .rank import rank_candidates
from .estimate import estimate_percent_upside

def recolectar_oportunidades_bomba_crypto(api_keys: Dict[str, str] = None, top_n: int = 3) -> List[Dict[str, Any]]:
    """
    Recolector rápido SOLO para cripto usando CoinGecko trending como primera señal.
    """
    raw = fetch_coingecko_trending(max_items=7)
    enriched = []
    for it in raw:
        price = it.get("price") or {}
        last_price = price.get("price")
        # heurística de % estimado para trending social (volátil, pero realista para 24–48h)
        lo, hi = estimate_percent_upside(
            it.get("catalysts") or [{"label": "Social Trending", "score": 0.6}],
            last_price,
            is_penny=False
        )
        # Empujamos un poco el rango superior para memecoins ultra volátiles si precio < $0.01
        if last_price and last_price < 0.01:
            hi = int(round(hi * 1.25))

        enriched.append({
            **it,
            "est_pct": (lo, hi),
            "why": it.get("why") or "Señal social en máximos (CoinGecko Trending).",
        })

    ranked = rank_candidates(enriched)
    # devolvé top N; si no hay nada convincente, devolvé lista vacía (transparencia)
    return ranked[:top_n]
