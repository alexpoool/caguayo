"""Recuperación textual PostgreSQL; solo datos previamente indexados."""
import hashlib
import unicodedata

from sqlalchemy import text

from src.agent.domain.tools import DocumentSearchArguments

DOCUMENT_DDL = (
    """
    CREATE TABLE IF NOT EXISTS agent_document_chunks (
        id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
        document_key varchar(100) NOT NULL,
        id_grupo integer NOT NULL REFERENCES grupo(id_grupo),
        titulo varchar(150) NOT NULL,
        version varchar(64) NOT NULL,
        fragmento integer NOT NULL CHECK (fragmento > 0),
        texto varchar(800) NOT NULL CHECK (length(texto) > 0),
        sha256 varchar(64) NOT NULL,
        UNIQUE (document_key, id_grupo, version, fragmento)
    )
    """,
    """
    CREATE INDEX IF NOT EXISTS ix_agent_document_fts
    ON agent_document_chunks USING gin
        (to_tsvector('spanish'::regconfig, titulo || ' ' || texto))
    """,
    """
    CREATE INDEX IF NOT EXISTS ix_agent_document_group
    ON agent_document_chunks (id_grupo)
    """,
)


def split_document(content: str) -> tuple[str, ...]:
    """Texto plano UTF-8, máximo 40k caracteres, fragmentos <=800 sin pérdida."""
    if type(content) is not str or len(content) > 40_000:
        raise ValueError("Documento demasiado grande o inválido.")
    content = unicodedata.normalize("NFC", content).strip()
    if not content or any(ord(ch) < 32 and ch not in "\t\r\n" for ch in content):
        raise ValueError("Documento vacío o inválido.")
    chunks = []
    while content:
        cut = min(800, len(content))
        if cut < len(content):
            split = content.rfind(" ", 400, cut)
            if split > 0:
                cut = split + 1
        chunks.append(content[:cut])
        content = content[cut:]
    return tuple(chunks)


async def search_documents(db, user_id: int, args: DocumentSearchArguments):
    # ACL aplicada ANTES de rank/limit. No se aceptan nombres de tabla ni rutas.
    query = text("""
        WITH q AS (SELECT plainto_tsquery('spanish'::regconfig, :query) AS terms)
        SELECT d.id, d.titulo, d.version, d.fragmento, d.texto, d.sha256
        FROM agent_document_chunks d CROSS JOIN q
        JOIN usuarios u ON u.id_grupo = d.id_grupo AND u.id_usuario = :uid
        WHERE to_tsvector('spanish'::regconfig, d.titulo || ' ' || d.texto) @@ q.terms
        ORDER BY ts_rank_cd(to_tsvector('spanish'::regconfig, d.titulo || ' ' || d.texto), q.terms) DESC,
                 d.id ASC
        LIMIT :lim
    """)
    rows = (await db.exec(query, params={"query": args.query, "uid": user_id, "lim": args.limit + 1})).all()
    keys = ("titulo", "version", "fragmento", "texto", "sha256")
    result = []
    for row in rows:
        facts = dict(zip(keys, row[1:], strict=True))
        if hashlib.sha256(facts["texto"].encode("utf-8")).hexdigest() != facts["sha256"]:
            raise ValueError("Fragmento inconsistente.")
        result.append((row[0], facts))
    return result
