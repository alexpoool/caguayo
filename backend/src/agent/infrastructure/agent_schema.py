"""Esquema experimental independiente de las migraciones y mensajería."""
from src.agent.infrastructure.document_store import DOCUMENT_DDL

AGENT_DDL = (*DOCUMENT_DDL, """
CREATE TABLE IF NOT EXISTS agent_conversations (
    id uuid PRIMARY KEY,
    owner_id integer NOT NULL REFERENCES usuarios(id_usuario),
    title varchar(100) NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now()
)
""", """
CREATE TABLE IF NOT EXISTS agent_jobs (
    id uuid PRIMARY KEY,
    conversation_id uuid NOT NULL REFERENCES agent_conversations(id) ON DELETE CASCADE,
    session_id integer NOT NULL,
    group_id integer NOT NULL,
    question varchar(1200) NOT NULL,
    reference_date date NOT NULL,
    state varchar(12) NOT NULL DEFAULT 'pending'
        CHECK (state IN ('pending','running','completed','failed')),
    created_at timestamptz NOT NULL DEFAULT now(),
    started_at timestamptz,
    finished_at timestamptz,
    claim_id uuid,
    result jsonb,
    error_code varchar(32),
    CHECK ((state = 'completed') = (result IS NOT NULL))
)
""", """
CREATE INDEX IF NOT EXISTS ix_agent_conversation_owner
ON agent_conversations(owner_id, created_at DESC)
""", """
CREATE INDEX IF NOT EXISTS ix_agent_jobs_pending
ON agent_jobs(state, created_at, id)
""", """
CREATE INDEX IF NOT EXISTS ix_agent_jobs_conversation
ON agent_jobs(conversation_id, created_at, id)
""")
