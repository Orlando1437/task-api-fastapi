"""Contraseñas (bcrypt) y tokens JWT."""
from datetime import datetime, timedelta, timezone

import bcrypt
import jwt

from app.core.config import JWT_ALGORITMO, JWT_EXPIRA_MINUTOS, JWT_SECRET


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verificar_password(password: str, password_hash: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))
    except ValueError:
        return False


# Hash de una contraseña que nadie tiene: se usa para que un usuario inexistente
# tarde lo mismo en responder que una contraseña incorrecta (no se puede adivinar quién existe).
HASH_FALSO = hash_password("usuario-que-no-existe")


def crear_token(id_usuario: int) -> tuple[str, int]:
    """Devuelve el token y en cuántos segundos vence."""
    ahora = datetime.now(timezone.utc)
    vence = ahora + timedelta(minutes=JWT_EXPIRA_MINUTOS)
    datos = {"sub": str(id_usuario), "iat": ahora, "exp": vence}
    return jwt.encode(datos, JWT_SECRET, algorithm=JWT_ALGORITMO), JWT_EXPIRA_MINUTOS * 60


def leer_token(token: str) -> int | None:
    """Id del usuario si el token es válido y no venció; si no, None."""
    try:
        datos = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITMO], options={"require": ["sub", "exp"]})
        return int(datos["sub"])
    except (jwt.PyJWTError, ValueError):
        return None
