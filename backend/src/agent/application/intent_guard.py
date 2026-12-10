"""Guardas conservadoras de intención; no sustituyen la autorización del catálogo.

Solo restringen casos léxicos claros. Una pregunta ambigua sigue necesitando
planificación y validación; no se afirma que estas reglas cubran todo el español.
"""
import re
import unicodedata

from src.agent.domain.tools import ToolName

_WRITE = re.compile(
    r"^(?:(?:por favor|puedes|podrias|quiero que|necesito que|no)\s+)*"
    r"(?:elimina(?:r)?|borra(?:r)?|crea(?:r)?|actualiza(?:r)?|"
    r"modifica(?:r)?|inserta(?:r)?|registra(?:r)?|"
    r"cancela(?:r)?|archiva(?:r)?|desactiva(?:r)?|"
    r"edita(?:r)?|suprime|suprimir|da de baja)\b"
)
_DOMAINS = {
    "clientes": (
        r"\bclientes?\b",
        frozenset({ToolName.CLIENTE, ToolName.BUSCAR_CLIENTES, ToolName.CONTAR_CLIENTES}),
    ),
    "contratos": (
        r"\bcontratos?\b",
        frozenset({ToolName.CONTRATO, ToolName.BUSCAR_CONTRATOS,
                   ToolName.CONTRATOS_POR_VENCER, ToolName.CONTAR_VENCIMIENTOS,
                   ToolName.TOTAL_CONTRATOS}),
    ),
    "productos": (
        r"\bproductos?\b",
        frozenset({ToolName.PRODUCTO, ToolName.BUSCAR_PRODUCTOS, ToolName.STOCK_PRODUCTO}),
    ),
}
_DOCUMENT = re.compile(r"\b(?:en (?:los |las )?documentos?|en (?:el |los )?manual(?:es)?|segun (?:el |los )?documentos?)\b")


def normalize(question: str) -> str:
    text = unicodedata.normalize("NFKD", question.casefold())
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    return " ".join(re.sub(r"[^\w]+", " ", text).split())


def explicit_write(question: str) -> bool:
    return _WRITE.match(normalize(question)) is not None


def narrow_tools(question: str, allowed: frozenset[ToolName]) -> frozenset[ToolName]:
    """Intersecta herramientas, nunca concede permisos ni elige argumentos."""
    text = normalize(question)
    if _DOCUMENT.search(text):
        return allowed & {ToolName.BUSCAR_DOCUMENTOS}
    domains = [tools for pattern, tools in _DOMAINS.values() if re.search(pattern, text)]
    if len(domains) == 1:
        return allowed & domains[0]
    return allowed
