# backend/app.py
from typing import Any, Dict, List, Optional
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

# --- asegurar import de 'core' (está como hermano de backend) ---
import os, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

# --- cargar .env de la RAÍZ del proyecto (para que 'config.py' tenga vars) ---
try:
    from dotenv import load_dotenv
    load_dotenv(os.path.join(ROOT, ".env"))
except Exception:
    # si no existe python-dotenv igual seguimos; tu core debe tolerar faltantes
    pass

# ---- importa tu lógica real del core ----
from core.recolector import (
    recolectar_oportunidades,
    recolectar_oportunidades_bomba_crypto,
)
from core.ranking import rank_items

app = FastAPI(title="RFC Backend", version="1.0")

# CORS abierto para desarrollo; en prod, poné tu dominio en allow_origins
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# -------- modelos --------
class RecoRequest(BaseModel):
    monto: Optional[float] = 500
    plazo: Optional[str] = "corto"   # corto | medio | largo (no usado por core hoy)
    riesgo: Optional[str] = "medio"  # bajo | medio | alto | extremo (no usado por core hoy)
    sector: Optional[str] = None     # opcional, para futuro
    terms: Optional[List[str]] = None  # keywords opcionales para tu recolector

# -------- endpoints --------
@app.get("/api/ping")
def ping():
    return {"ok": True, "service": "rfc-backend", "engine": "real"}

@app.post("/api/recomendaciones")
def recomendaciones(req: RecoRequest):
    """
    Usa tu recolector (reddit/twitter/noticias), deduplica y luego rankea.
    Devuelve una lista normalizada apta para el frontend.
    """
    try:
        # recolectamos varios y dejamos que el ranker elija top-N
        crudos = recolectar_oportunidades(
            max_items=20,
            terms=req.terms,
        )
        top = rank_items(crudos, top_n=5)

        items: List[Dict[str, Any]] = []
        for it in top:
            title = (it.get("title") or it.get("titulo") or "").strip()
            url = (it.get("url") or it.get("link") or "").strip()
            tickers = it.get("tickers") or []
            items.append({
                "ticker": tickers[0] if tickers else None,
                "tipo": "noticia/senal",
                "precio": None,  # si luego querés, cotizamos en otro endpoint
                "motivo": title,
                "url": url,
                "tags": it.get("tags") or [],
                "source": it.get("source") or it.get("fuente") or it.get("source_domain"),
            })
        return {"items": items}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/bomba")
def bomba():
    """
    Usa tu recolector 'bomba' (CoinGecko trending cripto) y devuelve top 3 normalizado.
    """
    try:
        bombas = recolectar_oportunidades_bomba_crypto(api_keys=None, top_n=3)
        items: List[Dict[str, Any]] = []
        for b in bombas:
            price = (b.get("price") or {}).get("price")
            lo, hi = b.get("est_pct") or (None, None)
            items.append({
                "activo": b.get("symbol") or b.get("name") or b.get("id") or "N/A",
                "tipo": "crypto",
                "precio": price,
                "motivo": b.get("why") or "Trending",
                "estimacion": f"{lo}%–{hi}%" if (lo is not None and hi is not None) else None,
                "disponible_en": ["Robinhood"] if b.get("on_robinhood") else [],
                "url": b.get("url") or b.get("coingecko_url"),
                "disclaimer": "Oportunidad altamente especulativa",
            })
        return {"items": items}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
