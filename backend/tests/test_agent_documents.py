import hashlib
from unittest.mock import AsyncMock

import pytest

from src.agent.application.tool_catalog import ToolCatalog
from src.agent.domain.tools import ToolDenied, ToolInvalid, ToolName
from src.agent.infrastructure.document_store import split_document


def test_chunks_are_bounded_and_lossless():
    text = "Procedimiento de recepción de productos. " * 80
    chunks = split_document(text)
    assert all(0 < len(chunk) <= 800 for chunk in chunks)
    assert "".join(chunks) == text.strip()


@pytest.mark.parametrize("text", ["", " ", "x" * 40001, "bad\x00"])
def test_invalid_document(text):
    with pytest.raises(ValueError):
        split_document(text)


@pytest.mark.asyncio
async def test_document_permissions_and_evidence():
    source = AsyncMock()
    source.permissions.return_value = frozenset(["agente_documentos"])
    fragment = "La recepción requiere un acta."
    source.search_authorized.return_value = [(7, {
        "titulo": "Procedimiento sintético", "version": "1",
        "fragmento": 1, "texto": fragment,
        "sha256": hashlib.sha256(fragment.encode()).hexdigest(),
    })]
    catalog = ToolCatalog(source)
    assert [s["name"] for s in await catalog.available()] == ["buscar_documentos"]
    result = await catalog.invoke("buscar_documentos", {"query": "recepción"})
    assert result.tool == ToolName.BUSCAR_DOCUMENTOS
    assert result.matches[0].reference == "agent_document_chunks:7"
    assert result.matches[0].facts.texto == fragment
    source.permissions.return_value = frozenset(["contratos"])
    with pytest.raises(ToolDenied):
        await catalog.invoke("buscar_documentos", {"query": "recepción"})
    assert source.search_authorized.await_count == 1


@pytest.mark.asyncio
@pytest.mark.parametrize("args", [{"query": "aa", "limit": 6}, {"query": "aa", "path": "/etc/passwd"}, {"query": " "}])
async def test_document_args_rejected(args):
    source = AsyncMock()
    with pytest.raises(ToolInvalid):
        await ToolCatalog(source).invoke("buscar_documentos", args)
    source.permissions.assert_not_awaited()
