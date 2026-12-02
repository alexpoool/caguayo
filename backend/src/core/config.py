from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    DEFAULT_MONEDA_ID: int = 277
    DEFAULT_DEPENDENCIA_ID: int = 4
    DEFAULT_PORCENTAJE_COMISION: float = 10.0
    DEFAULT_TRIBUTARIO: float = 5.0

    # Branding de la instalación: nombre corto de la empresa cliente y
    # su razón social para documentos. Cada despliegue lo configura en
    # su .env; el default de fábrica es el cliente de origen (Caguayo).
    EMPRESA_NOMBRE: str = "Caguayo"
    EMPRESA_RAZON_SOCIAL: str = "CAGUAYO S.A."

    SECRET_KEY: str = "change-me-in-production"

    # Messaging / thesis prototype.
    KAFKA_ENABLED: bool = False
    KAFKA_BOOTSTRAP_SERVERS: str = "localhost:9092"
    KAFKA_MESSAGE_TOPIC: str = "caguayo.messages"

    # Prototipo aislado; requiere un tenant de pruebas explícito.
    AGENT_ENABLED: bool = False
    AGENT_TEST_TENANT: str = ""
    AGENT_STRUCTURED_OUTPUT: bool = False
    AGENT_RETRY_INVALID: bool = False
    AGENT_HYBRID_GENERATION: bool = False

    # llama.cpp can expose an OpenAI-compatible HTTP API.
    LLM_PROVIDER: str = "llama.cpp"
    LLM_BASE_URL: str = "http://127.0.0.1:8080/v1"
    LLM_MODEL: str = "local-model"
    LLM_TIMEOUT_SECONDS: float = Field(default=120, ge=1, le=600)
    LLM_MAX_INPUT_CHARS: int = Field(default=8000, ge=1, le=80000)
    LLM_TEMPERATURE: float = Field(default=0.2, ge=0, le=2, allow_inf_nan=False)
    LLM_MAX_TOKENS: int = Field(default=256, ge=1, le=2048)

    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore",
    )


settings = Settings()
