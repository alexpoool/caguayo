"""Cola y conversaciones privadas PostgreSQL. Solo tenant experimental explícito."""
import json
import re
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from datetime import date
from uuid import UUID, uuid4

from sqlalchemy import text
from sqlalchemy.engine import make_url

from src.agent.application.tool_catalog import tool_spec
from src.agent.domain.grounded import GroundedResult, GroundedStatus
from src.agent.domain.tools import ToolDenied, ToolName

_LOCK = 19062026
_MAX_PENDING = 20


class AgentStoreError(RuntimeError):
    pass


class AgentBusy(AgentStoreError):
    pass


class AgentNotFound(AgentStoreError):
    pass


@dataclass(frozen=True, slots=True)
class Identity:
    user_id: int
    session_id: int
    group_id: int
    permissions: frozenset[str]
    token: str = field(repr=False)


def valid_tenant(tenant):
    return isinstance(tenant, str) and re.fullmatch(r"agent_tesis_[0-9a-f]{32}_a", tenant) is not None


def experimental_engine(tenant):
    from src.database.connection import DATABASE_URL, _get_engine_for_db

    url = make_url(DATABASE_URL)
    if (not valid_tenant(tenant) or url.get_backend_name() != "postgresql"
            or url.host not in {"localhost", "127.0.0.1", "::1"} or url.query):
        raise AgentStoreError("Se requiere una base experimental local.")
    engine = _get_engine_for_db(tenant)
    if engine.echo or engine.url.database != tenant:
        raise AgentStoreError("Conexión experimental incorrecta.")
    return engine


async def _identity(conn, tenant, *, token=None, session_id=None, user_id=None):
    from src.services.auth_service import decode_token

    if token is None and session_id is None:
        raise ToolDenied("Sesión no autorizada.")
    row = (await conn.execute(text("""
        SELECT s.id_sesion, s.id_usuario, s.token, u.id_grupo
        FROM sesion s JOIN usuarios u ON u.id_usuario=s.id_usuario
        WHERE s.base_datos=:tenant AND s.fecha_expiracion > (now() AT TIME ZONE 'UTC')
          AND ((CAST(:token AS text) IS NOT NULL AND s.token=:token)
               OR (CAST(:sid AS integer) IS NOT NULL AND s.id_sesion=:sid))
    """), {"tenant": tenant, "token": token, "sid": session_id})).mappings().one_or_none()
    if row is None:
        raise ToolDenied("Sesión no autorizada.")
    payload = decode_token(row["token"])
    if (not payload or payload.get("exp") is None or payload.get("base_datos") != tenant
            or payload.get("sub") != str(row["id_usuario"])
            or (user_id is not None and user_id != row["id_usuario"])):
        raise ToolDenied("Sesión no autorizada.")
    permissions = frozenset((await conn.execute(text("""
        SELECT f.nombre FROM grupo_funcionalidad gf JOIN funcionalidad f USING (id_funcionalidad)
        WHERE gf.id_grupo=:gid
    """), {"gid": row["id_grupo"]})).scalars().all())
    if "agente" not in permissions:
        raise ToolDenied("Sesión no autorizada.")
    return Identity(row["id_usuario"], row["id_sesion"], row["id_grupo"], permissions, row["token"])


class PostgresAgentQueue:
    def __init__(self, tenant):
        self.tenant = tenant
        self.engine = experimental_engine(tenant)

    @asynccontextmanager
    async def transaction(self):
        async with self.engine.begin() as conn:
            if (await conn.execute(text("SELECT current_database()"))).scalar_one() != self.tenant:
                raise AgentStoreError("Base experimental incorrecta.")
            await conn.execute(text("SET LOCAL statement_timeout = '5000ms'"))
            yield conn

    async def authenticate(self, token):
        async with self.transaction() as conn:
            return await _identity(conn, self.tenant, token=token)

    async def create_conversation(self, token, title):
        async with self.transaction() as conn:
            identity = await _identity(conn, self.tenant, token=token)
            cid = uuid4()
            await conn.execute(text("""
                INSERT INTO agent_conversations(id,owner_id,title) VALUES (:id,:uid,:title)
            """), {"id": cid, "uid": identity.user_id, "title": title})
            return {"id": cid, "title": title}

    async def conversations(self, token):
        async with self.transaction() as conn:
            identity = await _identity(conn, self.tenant, token=token)
            rows = (await conn.execute(text("""
                SELECT id,title,created_at FROM agent_conversations
                WHERE owner_id=:uid ORDER BY created_at DESC,id DESC LIMIT 50
            """), {"uid": identity.user_id})).mappings().all()
            return [dict(row) for row in rows]

    async def enqueue(self, token, conversation_id, job_id, question, reference_date):
        async with self.transaction() as conn:
            await conn.execute(text("SELECT pg_advisory_xact_lock(:key)"), {"key": _LOCK})
            identity = await _identity(conn, self.tenant, token=token)
            params = {"cid": conversation_id, "uid": identity.user_id, "jid": job_id}
            owner = (await conn.execute(text("""
                SELECT id FROM agent_conversations WHERE id=:cid AND owner_id=:uid
            """), params)).scalar_one_or_none()
            if owner is None:
                raise AgentNotFound("Conversación no encontrada.")
            old = (await conn.execute(text("""
                SELECT conversation_id,question,state FROM agent_jobs WHERE id=:jid
            """), params)).mappings().one_or_none()
            if old is not None:
                if old["conversation_id"] != conversation_id or old["question"] != question:
                    raise AgentNotFound("Solicitud no disponible.")
                return {"id": job_id, "state": old["state"]}
            count = (await conn.execute(text("""
                SELECT count(*) FROM agent_jobs WHERE state IN ('pending','running')
            """))).scalar_one()
            active = (await conn.execute(text("""
                SELECT count(*) FROM agent_jobs j JOIN agent_conversations c ON c.id=j.conversation_id
                WHERE c.owner_id=:uid AND j.state IN ('pending','running')
            """), params)).scalar_one()
            if count >= _MAX_PENDING or active >= 1:
                raise AgentBusy("Hay consultas pendientes. Intente más tarde.")
            await conn.execute(text("""
                INSERT INTO agent_jobs(id,conversation_id,session_id,group_id,question,reference_date)
                VALUES (:jid,:cid,:sid,:gid,:question,:ref)
            """), {**params, "sid": identity.session_id, "gid": identity.group_id,
                    "question": question, "ref": reference_date})
            return {"id": job_id, "state": "pending"}

    async def claim(self):
        async with self.transaction() as conn:
            await conn.execute(text("SELECT pg_advisory_xact_lock(:key)"), {"key": _LOCK})
            # No reintentar inferencias inciertas. El lease supera el timeout de 260 s.
            await conn.execute(text("""
                UPDATE agent_jobs SET state='failed',error_code='expired',finished_at=now()
                WHERE (state='running' AND started_at < now()-interval '10 minutes')
                   OR (state='pending' AND created_at < now()-interval '15 minutes')
            """))
            running = (await conn.execute(text("""
                SELECT 1 FROM agent_jobs WHERE state='running' LIMIT 1
            """))).scalar_one_or_none()
            if running is not None:
                return None
            row = (await conn.execute(text("""
                SELECT j.id,j.session_id,j.group_id,j.question,j.reference_date,c.owner_id
                FROM agent_jobs j JOIN agent_conversations c ON c.id=j.conversation_id
                WHERE j.state='pending' ORDER BY j.created_at,j.id LIMIT 1
                FOR UPDATE OF j SKIP LOCKED
            """))).mappings().one_or_none()
            if row is None:
                return None
            claim_id = uuid4()
            await conn.execute(text("""
                UPDATE agent_jobs SET state='running',started_at=now(),claim_id=:claim
                WHERE id=:id
            """), {"claim": claim_id, "id": row["id"]})
            return {**dict(row), "claim_id": claim_id}

    async def job_identity(self, job):
        async with self.transaction() as conn:
            identity = await _identity(conn, self.tenant, session_id=job["session_id"],
                                       user_id=job["owner_id"])
            if identity.group_id != job["group_id"]:
                raise ToolDenied("Autorización modificada.")
            return identity

    async def finish(self, job, *, result=None, error_code="execution_failed"):
        async with self.transaction() as conn:
            if result is not None:
                try:
                    identity = await _identity(conn, self.tenant, session_id=job["session_id"],
                                               user_id=job["owner_id"])
                    if identity.group_id != job["group_id"] or not await _visible(conn, identity, result):
                        raise ToolDenied("Autorización modificada.")
                except ToolDenied:
                    result = None
                    error_code = "access_denied"
            payload = result.model_dump_json() if result is not None else None
            updated = await conn.execute(text("""
                UPDATE agent_jobs SET state=:state,result=CAST(:result AS jsonb),
                    error_code=:error,finished_at=now()
                WHERE id=:id AND state='running' AND claim_id=:claim
            """), {"id": job["id"], "claim": job["claim_id"], "result": payload,
                   "state": "completed" if result is not None else "failed",
                   "error": None if result is not None else error_code})
            return updated.rowcount == 1

    async def history(self, token, conversation_id):
        async with self.transaction() as conn:
            identity = await _identity(conn, self.tenant, token=token)
            params = {"cid": conversation_id, "uid": identity.user_id}
            owner = (await conn.execute(text("""
                SELECT id FROM agent_conversations WHERE id=:cid AND owner_id=:uid
            """), params)).scalar_one_or_none()
            if owner is None:
                raise AgentNotFound("Conversación no encontrada.")
            rows = (await conn.execute(text("""
                SELECT id,question,state,created_at,finished_at,error_code,result,group_id
                FROM agent_jobs WHERE conversation_id=:cid
                ORDER BY created_at DESC,id DESC LIMIT 50
            """), params)).mappings().all()
            output = []
            for row in reversed(rows):
                item = dict(row)
                raw = item.pop("result")
                group = item.pop("group_id")
                item["result"] = None
                item["restricted"] = False
                if raw is not None:
                    try:
                        result = GroundedResult.model_validate(raw if isinstance(raw, dict) else json.loads(raw))
                        if group != identity.group_id or not await _visible(conn, identity, result):
                            item["restricted"] = True
                        else:
                            # Contexto interno no se expone; solo las citas que usó el modelo.
                            item["result"] = result.model_dump(mode="json", exclude={"context_citations"})
                    except (ValueError, TypeError):
                        item["restricted"] = True
                output.append(item)
            return output


async def _visible(conn, identity, result):
    if result.status != GroundedStatus.ANSWERED:
        return True
    if result.tool is None or not tool_spec(result.tool).allowed_by(identity.permissions):
        return False
    if result.tool == ToolName.BUSCAR_DOCUMENTOS:
        # Verificar TODA la evidencia que vio el modelo, no solo las citas elegidas.
        if not result.context_citations:
            return False
        for cite in result.context_citations:
            ev = cite.evidence
            row = (await conn.execute(text("""
                SELECT sha256,version,titulo,fragmento,texto FROM agent_document_chunks
                WHERE id=:id AND id_grupo=:gid
            """), {"id": ev.record_id, "gid": identity.group_id})).mappings().one_or_none()
            if row is None or any(row[k] != getattr(ev.facts, k) for k in row.keys()):
                return False
    return True
