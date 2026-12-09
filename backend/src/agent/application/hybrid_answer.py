"""Presentación determinista de agregados exactos; no ejecuta consultas."""
from src.agent.application.intent_guard import normalize
from src.agent.domain.tools import (
    AggregateEvidence, ClientCountArguments, ContractTotalArguments,
    ContractTotalFacts, CountFacts, DateRangeArguments, StockArguments, StockFacts, ToolName,
)
import re


def aggregate_answer(question: str, evidence: AggregateEvidence) -> str | None:
    """Solo renderiza operaciones explícitas. Incluye los filtros realmente aplicados.

    No determina autorización ni corrige argumentos, no calcula cifras nuevas.
    La selección semántica sigue siendo una etapa independiente.
    """
    text = normalize(question)
    tool, args, facts = evidence.tool, evidence.filters, evidence.facts
    count = re.search(r"\b(?:cuantos|cuantas|cuenta|contar|cantidad|numero|conteo)\b", text)
    if tool == ToolName.CONTAR_CLIENTES and isinstance(args, ClientCountArguments) and type(facts) is CountFacts:
        if not count or not re.search(r"\bclientes?\b", text):
            return None
        if re.search(r"\b(?:inactivos?|inactivas?)\b", text) and args.estado != "INACTIVO":
            return None
        if re.search(r"\b(?:activos?|activas?)\b", text) and args.estado != "ACTIVO":
            return None
        if re.search(r"\btodos\b", text) and args.estado != "TODOS":
            return None
        return f"Cantidad de clientes (estado: {args.estado}, ámbito: tenant): {facts.cantidad}."
    if tool == ToolName.CONTAR_VENCIMIENTOS and type(args) is DateRangeArguments and type(facts) is CountFacts:
        if not count or not re.search(r"\bcontratos?\b", text) or not re.search(r"\b(?:vigencia|venc\w*)\b", text):
            return None
        return (f"Contratos con fecha de vigencia entre {args.desde} y {args.hasta}, inclusive, "
                f"sin filtrar por estado: {facts.cantidad}.")
    if tool == ToolName.TOTAL_CONTRATOS and isinstance(args, ContractTotalArguments) and isinstance(facts, ContractTotalFacts):
        if not re.search(r"\b(?:suma|sumar|total)\b", text) or not re.search(r"\b(?:montos?|importes?)\b", text):
            return None
        if not re.search(r"\bcontratos?\b", text):
            return None
        return (f"Monto total: {facts.monto_total} {facts.moneda}; {facts.cantidad} contratos "
                f"(estado: {args.estado}, moneda ID {args.id_moneda}, vigentes en {args.en_fecha}).")
    if tool == ToolName.STOCK_PRODUCTO and isinstance(args, StockArguments) and isinstance(facts, StockFacts):
        if not re.search(r"\b(?:stock|existencias?)\b", text) or not re.search(r"\bproductos?\b", text):
            return None
        if re.search(r"\b(?:disponibilidad|disponible|dependencia|almacen)\b", text):
            return None
        return f"Stock físico total del producto ID {args.id_producto} en el tenant: {facts.stock_fisico}."
    return None
