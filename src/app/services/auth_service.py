import math
from datetime import timedelta

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.core.config import LOGIN_BLOQUEO_MINUTOS, LOGIN_MAX_INTENTOS
from app.core.database import ahora_utc
from app.core.security import HASH_FALSO, crear_token, hash_password, verificar_password
from app.exceptions.auth import (
    CredencialesInvalidasException,
    UsuarioBloqueadoException,
    UsuarioDuplicadoException,
)
from app.models.usuario import Usuario
from app.schemas.auth import PasswordUpdate, RegistroCreate


def registrar(db: Session, datos: RegistroCreate) -> Usuario:
    if db.scalar(select(Usuario.id).where(Usuario.usuario == datos.usuario)):
        raise UsuarioDuplicadoException("usuario")
    if db.scalar(select(Usuario.id).where(Usuario.email == datos.email)):
        raise UsuarioDuplicadoException("email")

    usuario = Usuario(
        usuario=datos.usuario,
        email=datos.email,
        nombre=datos.nombre,
        password_hash=hash_password(datos.password),
    )
    db.add(usuario)
    db.commit()
    db.refresh(usuario)
    return usuario


def login(db: Session, identificador: str, password: str) -> tuple[Usuario, str, int]:
    """Valida usuario (o correo) y contraseña. Devuelve el usuario, el token y sus segundos de validez.

    - El mensaje es el mismo si el usuario no existe o la contraseña está mal.
    - Tras LOGIN_MAX_INTENTOS fallos seguidos, la cuenta se bloquea LOGIN_BLOQUEO_MINUTOS.
    """
    identificador = identificador.strip().lower()
    usuario = db.scalar(
        select(Usuario).where(or_(Usuario.usuario == identificador, Usuario.email == identificador))
    )
    if usuario is None or usuario.estado != "ACTIVO":
        verificar_password(password, HASH_FALSO)  # mismo tiempo de respuesta que un fallo real
        raise CredencialesInvalidasException()

    ahora = ahora_utc()
    if usuario.bloqueado_hasta and usuario.bloqueado_hasta > ahora:
        restante = (usuario.bloqueado_hasta - ahora).total_seconds() / 60
        raise UsuarioBloqueadoException(max(1, math.ceil(restante)))

    if not verificar_password(password, usuario.password_hash):
        usuario.intentos_fallidos += 1
        if usuario.intentos_fallidos >= LOGIN_MAX_INTENTOS:
            usuario.bloqueado_hasta = ahora + timedelta(minutes=LOGIN_BLOQUEO_MINUTOS)
            usuario.intentos_fallidos = 0
        db.commit()
        raise CredencialesInvalidasException()

    usuario.intentos_fallidos = 0
    usuario.bloqueado_hasta = None
    usuario.ultimo_acceso = ahora
    db.commit()
    token, expira_en = crear_token(usuario.id)
    return usuario, token, expira_en


def cambiar_password(db: Session, usuario: Usuario, datos: PasswordUpdate) -> None:
    if not verificar_password(datos.password_actual, usuario.password_hash):
        raise CredencialesInvalidasException("La contraseña actual no es correcta.")
    usuario.password_hash = hash_password(datos.password_nueva)
    db.commit()
