import os
from pathlib import Path

from dotenv import load_dotenv

# En local se lee src/.env; en Docker las variables vienen de docker-compose.yml.
# No pisa variables que ya existan (así las pruebas pueden usar otra base).
load_dotenv(Path(__file__).resolve().parents[2] / ".env")


def _requerida(nombre: str) -> str:
    valor = os.getenv(nombre)
    if not valor:
        raise RuntimeError(f"Falta la variable de entorno {nombre} (ver src/.env.example)")
    return valor


DATABASE_URL: str = _requerida("DATABASE_URL")

APP_NAME: str = os.getenv("APP_NAME", "task-api")
# Zona horaria del negocio: define qué es "hoy" para saber si una tarea está vencida.
APP_TIMEZONE: str = os.getenv("APP_TIMEZONE", "America/Lima")
CORS_ORIGINS: list[str] = [
    o.strip() for o in os.getenv("CORS_ORIGINS", "").split(",") if o.strip()
]
# Flutter web en desarrollo abre un puerto distinto cada vez: se acepta cualquier puerto de localhost.
CORS_ORIGIN_REGEX: str | None = os.getenv("CORS_ORIGIN_REGEX", r"http://(localhost|127\.0\.0\.1)(:\d+)?") or None

# --- Autenticación (JWT) -------------------------------------------------------------------
JWT_SECRET: str = _requerida("JWT_SECRET")
JWT_ALGORITMO: str = "HS256"
JWT_EXPIRA_MINUTOS: int = int(os.getenv("JWT_EXPIRA_MINUTOS", "480"))
LOGIN_MAX_INTENTOS: int = int(os.getenv("LOGIN_MAX_INTENTOS", "5"))
LOGIN_BLOQUEO_MINUTOS: int = int(os.getenv("LOGIN_BLOQUEO_MINUTOS", "15"))

if len(JWT_SECRET) < 32:
    raise RuntimeError("JWT_SECRET debe tener al menos 32 caracteres")

DEFAULT_PAGE_LIMIT: int = int(os.getenv("DEFAULT_PAGE_LIMIT", "50"))
MAX_PAGE_LIMIT: int = int(os.getenv("MAX_PAGE_LIMIT", "200"))

# Base del campo "type" de los errores RFC 9457 (cada error tiene su sección en ese documento).
ERRORES_URL_BASE: str = os.getenv(
    "ERRORES_URL_BASE", "https://github.com/Orlando1437/task-api-fastapi/blob/main/docs/errores.md"
)
