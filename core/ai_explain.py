# core/ai_explain.py
from __future__ import annotations
from typing import Dict, Any, List
import httpx
from config import OPENAI_API_KEY, LLM_MODEL

def _heuristic_explanation(it: Dict[str, Any]) -> str:
    tags = [t.lower() for t in (it.get("tags") or [])]
    tick = ", ".join(it.get("tickers") or [])
    base = []

    if "fda" in tags:
        base.append("Evento regulatorio (FDA) puede actuar como catalizador en el corto plazo.")
    if "m&a" in tags:
        base.append("Rumores o anuncios de M&A suelen revalorizar la acción por prima de adquisición.")
    if "earnings" in tags:
        base.append("Resultados y guía recientes pueden cambiar expectativas y flujos de orden.")
    if "upgrade" in tags:
        base.append("Mejora de recomendación tiende a aumentar la visibilidad y el interés de inversores.")
    if "price target" in tags:
        base.append("Revisión de precio objetivo puede reforzar narrativa alcista.")
    if "clinical" in tags:
        base.append("Hitos clínicos (ensayos/fases) generan volatilidad por expectativas de datos.")
    if "partnership" in tags or "contract" in tags:
        base.append("Acuerdos/contratos mejoran la visibilidad comercial y flujos futuros.")

    if not base:
        base = ["Cobertura en medios financieros y flujo de noticias pueden atraer momentum de corto plazo."]

    if tick:
        base[-1] += f" En foco: {tick}."
    return " ".join(base[:2])

def llm_explain_item(it: Dict[str, Any], timeout: int = 12) -> str:
    if not OPENAI_API_KEY:
        return _heuristic_explanation(it)

    title = it.get("title") or it.get("titulo") or ""
    source = it.get("source") or it.get("fuente") or ""
    score = it.get("score", 0)
    tags = ", ".join(it.get("tags") or [])
    tickers = ", ".join(it.get("tickers") or [])

    sys_prompt = (
        "Eres un analista de eventos de mercado. Escribe en español, tono conciso y factual.\n"
        "Devuelve 2–3 líneas (máx ~320 caracteres) explicando por qué esta noticia podría "
        "impulsar el precio/volumen en los próximos días. Sin recomendaciones explícitas, "
        "sin emojis ni hashtags, sin hablar de tu rol."
    )
    user_prompt = (
        f"Título: {title}\nFuente: {source}\nScore: {score}\n"
        f"Tags: {tags}\nTickers: {tickers}\n"
        "Explica en 2–3 líneas el posible catalizador y el mecanismo de impacto a corto plazo."
    )

    try:
        with httpx.Client(timeout=timeout) as cli:
            r = cli.post(
                "https://api.openai.com/v1/chat/completions",
                headers={"Authorization": f"Bearer {OPENAI_API_KEY}"},
                json={
                    "model": LLM_MODEL or "gpt-4o-mini",
                    "messages": [
                        {"role": "system", "content": sys_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                    "temperature": 0.4,
                    "max_tokens": 140,
                    "presence_penalty": 0.0,
                    "frequency_penalty": 0.2,
                },
            )
            r.raise_for_status()
            data = r.json()
            txt = (data.get("choices", [{}])[0].get("message", {}) or {}).get("content", "") or ""
            txt = txt.strip().replace("\n\n", " ").replace("\n", " ")
            if not txt:
                return _heuristic_explanation(it)
            return txt
    except Exception:
        return _heuristic_explanation(it)
