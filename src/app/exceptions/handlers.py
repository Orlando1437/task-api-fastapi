import logging
import re

from fastapi import Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from sqlalchemy.exc import IntegrityError, OperationalError
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core.responses import problema
from app.exceptions.base import AppException

logger = logging.getLogger(__name__)

# Mensaje según el tipo de restricción (los nombres siguen CONVENCION_NOMBRES de core/database.py).
_MENSAJES_RESTRICCION = {
    "uq": "Ya existe un registro con esos datos.",
    "fk": "El registro relacionado no existe o no se puede usar.",
    "ck": "Algún dato no cumple las reglas permitidas.",
}
# MySQL nombra la restricción dentro del mensaje: "for key 'tabla.uq_...'", "CONSTRAINT `fk_...`",
# "Check constraint 'ck_...' is violated".
_RESTRICCION_MYSQL = re.compile(r"\b((?:uq|fk|ck|pk)_[a-z0-9_]+)")


def app_exception_handler(request: Request, exc: AppException):
    return problema(request, exc.http_status, exc.message, exc.codigo, exc.titulo, exc.data, exc.headers)


def http_exception_handler(request: Request, exc: StarletteHTTPException):
    mensajes = {404: "La ruta solicitada no existe.", 405: "Método no permitido."}
    return problema(request, exc.status_code, mensajes.get(exc.status_code, str(exc.detail)))


def validation_exception_handler(request: Request, exc: RequestValidationError):
    errores = jsonable_encoder(exc.errors())
    primero = errores[0] if errores else {}
    campo = ".".join(str(p) for p in primero.get("loc", []) if p not in ("body", "query", "path"))
    mensaje = primero.get("msg", "Datos no válidos.").removeprefix("Value error, ")
    if campo:
        mensaje = f"{campo}: {mensaje}"
    return problema(request, 422, mensaje, "datos-invalidos", "Datos inválidos", {"errores": errores})


_MYSQL_CHECK_VIOLADO = 3819


def operational_error_handler(request: Request, exc: OperationalError):
    """PyMySQL informa una restricción CHECK violada como OperationalError (no IntegrityError)."""
    if exc.orig is not None and getattr(exc.orig, "args", (None,))[0] == _MYSQL_CHECK_VIOLADO:
        return integrity_error_handler(request, exc)
    return generic_exception_handler(request, exc)


def integrity_error_handler(request: Request, exc: IntegrityError | OperationalError):
    encontrada = _RESTRICCION_MYSQL.search(str(exc.orig))
    restriccion = encontrada.group(1) if encontrada else ""
    mensaje = _MENSAJES_RESTRICCION.get(restriccion[:2], "No se pudo guardar el registro.")
    if not restriccion or restriccion.startswith("pk_"):
        logger.exception("Error de integridad sin restricción conocida")
    return problema(request, 409, mensaje, "conflicto", "Conflicto con un registro existente",
                    {"restriccion": restriccion} if restriccion else None)


def generic_exception_handler(request: Request, exc: Exception):
    logger.exception("Error no controlado en %s %s", request.method, request.url.path)
    return problema(request, 500, "Error interno del servidor.")
