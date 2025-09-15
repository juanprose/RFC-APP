# core/rank.py
from datetime import datetime, timezone

# Parámetros suaves por defecto
MIN_PRICE_USD = 0.00000001  # cripto puede ser ínfimo; no filtramos por precio acá
BOMB_TIMEWINDOW_HOURS = 48

def rank_candidates(items):
    """
    Ordena candidatos por: (1) fuerza de catalizadores, (2) frescura temporal, (3) disponibilidad de precio.
    Devuelve la lista ordenada (desc).
    """
    def score(it):
        s = 0.0
        # 1) Suma de puntajes de catalizadores (si existen)
        for h in it.get("catalysts", []):
            s += float(h.get("score", 0.0))

        # 2) Más reciente = mejor
        ts = it.get("published_at")
        if isinstance(ts, datetime):
            age_h = (datetime.now(timezone.utc) - ts).total_seconds() / 3600.0
            # si es < ventana, sumamos; si envejece, baja
            freshness = max(0.0, 2.0 - (age_h / max(1.0, BOMB_TIMEWINDOW_HOURS)) * 2.0)
            s += freshness

        # 3) Bonus si trae precio (mejor UX)
        p = (it.get("price") or {}).get("price")
        if p is not None:
            s += 0.3

        # 4) Si marca “Social Trending”, pequeño plus
        if any(h.get("label") == "Social Trending" for h in it.get("catalysts", [])):
            s += 0.2

        return s

    items = list(items or [])
    items.sort(key=score, reverse=True)
    return items
