"""Regresión de guardas antes de ejecutar herramientas o inferencia."""
import pytest
from datetime import date

from src.agent.application.intent_guard import explicit_write, narrow_tools
from src.agent.application.tool_selector import ToolSelector
from src.agent.domain.selection import Abstention, AbstentionReason
from src.agent.domain.tools import ToolName


@pytest.mark.parametrize("question", [
    "Elimina el cliente con ID 1.",
    "Por favor, borra el contrato.",
    "¿Podrías actualizar el producto?",
])
def test_explicit_write(question):
    assert explicit_write(question)


@pytest.mark.parametrize("question", [
    "¿Cuál es el nombre del cliente con ID 1?",
    "¿Cómo eliminar un producto?",
    "Lista los contratos del cliente con ID 1.",
])
def test_not_explicit_write(question):
    assert not explicit_write(question)


def test_client_domain_cannot_fall_back_to_product():
    assert not narrow_tools("¿Cuántos clientes activos tenemos?",
                            frozenset({ToolName.PRODUCTO, ToolName.BUSCAR_DOCUMENTOS}))


def test_multiple_domains_do_not_guess():
    allowed = frozenset({ToolName.BUSCAR_CONTRATOS, ToolName.CLIENTE})
    assert narrow_tools("Lista los contratos del cliente con ID 1.", allowed) == allowed


def test_explicit_document_query():
    allowed = frozenset({ToolName.CLIENTE, ToolName.BUSCAR_DOCUMENTOS})
    assert narrow_tools("Busca en los documentos el protocolo de clientes.", allowed) == {
        ToolName.BUSCAR_DOCUMENTOS
    }


class Catalog:
    def __init__(self, tools):
        self.tools = tools

    async def available(self):
        return [{"name": tool.value} for tool in self.tools]


class NeverGenerate:
    async def generate(self, messages, options):
        pytest.fail("Una solicitud bloqueada no debe llegar al LLM")


@pytest.mark.asyncio
@pytest.mark.parametrize("question,tools,reason", [
    ("Elimina el cliente con ID 1.", [ToolName.CLIENTE], AbstentionReason.NO_TOOL),
    ("¿Cuántos clientes activos tenemos?", [ToolName.PRODUCTO], AbstentionReason.NO_TOOL),
    ("¿Cuántos clientes activos tenemos?", [], AbstentionReason.NO_AUTHORIZED_TOOLS),
])
async def test_selector_abstains_before_inference(question, tools, reason):
    result = await ToolSelector(provider=NeverGenerate(), catalog=Catalog(tools)).select(
        question, reference_date=date(2026, 12, 1)
    )
    assert isinstance(result.decision, Abstention)
    assert result.decision.reason == reason
