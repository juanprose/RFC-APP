# core/formatters.py
try:
    from .policy import DISCLAIMER
except Exception:
    DISCLAIMER = ("⚠️ Esto NO es asesoramiento financiero. Son ideas especulativas con "
                  "riesgo MUY alto. Podés perder parte o todo el capital.")

def _fmt_price(p):
    try:
        # precios muy chicos (memecoins) con más decimales
        if p is None:
            return "—"
        if p >= 1:
            return f"${p:,.2f}"
        if p >= 0.01:
            return f"${p:,.4f}"
        return f"${p:.8f}"
    except Exception:
        return "—"

def format_bomba_item(it: dict) -> str:
    t = it.get("type") or "Acción/Cripto"
    sym = (it.get("price") or {}).get("symbol") or it.get("symbol") or "—"
    p = (it.get("price") or {}).get("price")
    price_str = _fmt_price(p)
    lo, hi = it.get("est_pct", (None, None))
    est = f"{lo}%–{hi}%" if (lo is not None and hi is not None) else "n/d"
    why = it.get("why") or "Catalizador reciente con potencial de movimiento en 24–48h."
    url = it.get("url") or ""

    # Nota: Markdown simple; evitamos caracteres raros.
    return (
        f"🔥 *BOMBA {t}* — *{sym}*\n"
        f"• Precio: *{price_str}*\n"
        f"• Subida estimada (24–48h): *{est}*\n"
        f"• ¿Por qué? {why}\n"
        f"• Fuente: {url}\n"
        f"{DISCLAIMER}"
    )

def format_bomba_list(items: list) -> str:
    if not items:
        return ("Hoy no encontré ninguna oportunidad que cumpla con el perfil de *BOMBA* "
                "(alto potencial 24–48h). Probá en unas horas o mañana. "
                + DISCLAIMER)
    return "\n\n".join(format_bomba_item(it) for it in items)
