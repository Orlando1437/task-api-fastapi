from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.security import leer_token
from app.dependencies.database import get_db
from app.exceptions.auth import NoAutenticadoException, TokenInvalidoException
from app.models.usuario import Usuario

# auto_error=False: si falta el token, respondemos con nuestro propio error RFC 9457.
_bearer = HTTPBearer(auto_error=False, description="Token que devuelve POST /api/auth/login")


def get_usuario_actual(
    credenciales: HTTPAuthorizationCredentials | None = Depends(_bearer),
    db: Session = Depends(get_db),
) -> Usuario:
    if credenciales is None:
        raise NoAutenticadoException()
    id_usuario = leer_token(credenciales.credentials)
    if id_usuario is None:
        raise TokenInvalidoException()
    usuario = db.get(Usuario, id_usuario)
    # Un usuario desactivado deja de poder usar sus tokens aunque no hayan vencido.
    if usuario is None or usuario.estado != "ACTIVO":
        raise TokenInvalidoException()
    return usuario
