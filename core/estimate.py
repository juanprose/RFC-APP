# core/estimate.py
from statistics import mean

# Bandas base por tipo de catalizador (puertas de entrada simples)
BASE_MOVE = {
    "FDA approval/clearance": (20, 60),
    "Clinical results": (15, 45),
    "M&A": (10, 30),
    "Contracts/Partnerships": (8, 25),
    "IPO/Listing": (10, 35),
    "Short squeeze setup": (25, 120),
    "Earnings/Guidance beat": (5, 20),
    "Analyst Upgrade": (3, 12),
    "Social Trending": (12, 45),  # útil para cripto trending
}

def estimate_percent_upside(catalyst_hits, last_price, is_penny=False):
    """
    Devuelve (lo, hi) como enteros. Heurística simple y estable.
    """
    hits = catalyst_hits or []
    bands = [BASE_MOVE[h["label"]] for h in hits if h.get("label") in BASE_MOVE]
    if not bands:
        bands = [(5, 15)]

    lo = mean(b[0] for b in bands)
    hi = mean(b[1] for b in bands)

    # Ajustes suaves
    if is_penny:
        hi *= 1.25
        lo *= 1.10
    if last_price and last_price < 0.01:
        hi *= 1.15

    return (round(lo), round(hi))
