# core/policy.py
from __future__ import annotations
import os, re
from typing import List, Pattern

def _flag(name: str, default: bool) -> bool:
    v = (os.getenv(name, "") or "").strip().lower()
    if v in ("1", "true", "yes", "on"): return True
    if v in ("0", "false", "no", "off"): return False
    return default

BOMBA_REQUIRE_SIGNAL: bool = _flag("BOMBA_REQUIRE_SIGNAL", True)
BOMBA_ONLY_TOP_TIER: bool  = _flag("BOMBA_ONLY_TOP_TIER", False)
BOMBA_BLOCK_PRESALE: bool  = _flag("BOMBA_BLOCK_PRESALE", True)
BOMBA_EXCLUDE_NON_US: bool = _flag("BOMBA_EXCLUDE_NON_US", False)

_SPAM_LAW = [
    r"\b(class action|lawsuit|investigation|shareholder (?:alert|rights))\b",
    r"\b(deadline)\b",
    r"\b(rosen law firm|pomerantz|glancy prongay|bragar eagel|hagens berman|bernstein liebhard|faruqi)\b",
    r"\b(portnoy law|levi & korsinsky|jakubowitz law|kuznicki law)\b",
]
BANNED_TITLE_PATTERNS: List[Pattern] = [re.compile(p, re.I) for p in _SPAM_LAW]

_NON_US_EXCH = [r"\bASX\b", r"\bTSX\b", r"\bLSE\b", r"\bAIM\b", r"\bHKEX\b", r"\bNSE\b", r"\bBSE\b", r"\bJSE\b", r"\bSGX\b"]
NON_US_TITLE_PATTERNS: List[Pattern] = [re.compile(p, re.I) for p in _NON_US_EXCH]

# core/policy.py
BOMB_OBJECTIVE = "Detectar oportunidades especulativas que puedan subir MUCHO en 24–48 horas."
DISCLAIMER = (
    "⚠️ Esto NO es asesoramiento financiero. Son ideas especulativas con riesgo MUY alto. "
    "Podés perder parte o todo el capital."
)
