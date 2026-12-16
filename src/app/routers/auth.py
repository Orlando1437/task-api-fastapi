from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.responses import ApiResponse, ok
from app.dependencies.auth import get_usuario_actual
from app.dependencies.database import get_db
from app.models.usuario import Usuario
from app.schemas.auth import LoginRequest, PasswordUpdate, RegistroCreate, TokenOut, UsuarioOut
from app.services import auth_service

router = APIRouter(prefix="/api/auth", tags=["Autenticación"])


@router.post(
    "/registro",
    status_code=201,
    response_model=ApiResponse,
    summary="Crear cuenta",
    description="Registra un usuario nuevo. La contraseña se guarda cifrada con bcrypt.",
)
def registrar(datos: RegistroCreate, db: Session = Depends(get_db)):
    usuario = auth_service.registrar(db, datos)
    return ok(UsuarioOut.model_validate(usuario), "Cuenta creada correctamente")


@router.post(
    "/login",
    response_model=ApiResponse,
    summary="Iniciar sesión",
    description=(
        "Recibe el usuario (o correo) y la contraseña y devuelve un token JWT. Envíalo en las demás "
        "peticiones como `Authorization: Bearer <token>`. Tras varios intentos fallidos seguidos, "
        "la cuenta se bloquea unos minutos."
    ),
)
def login(datos: LoginRequest, db: Session = Depends(get_db)):
    usuario, token, expira_en = auth_service.login(db, datos.usuario, datos.password)
    respuesta = TokenOut(token=token, expira_en=expira_en, usuario=UsuarioOut.model_validate(usuario))
    return ok(respuesta, f"Bienvenido, {usuario.nombre}")


@router.get(
    "/me",
    response_model=ApiResponse,
    summary="Mi cuenta",
    description="Datos del usuario dueño del token.",
)
def yo(usuario: Usuario = Depends(get_usuario_actual)):
    return ok(UsuarioOut.model_validate(usuario))


@router.patch(
    "/password",
    response_model=ApiResponse,
    summary="Cambiar contraseña",
    description="Pide la contraseña actual y la nueva.",
)
def cambiar_password(
    datos: PasswordUpdate,
    usuario: Usuario = Depends(get_usuario_actual),
    db: Session = Depends(get_db),
):
    auth_service.cambiar_password(db, usuario, datos)
    return ok(message="Contraseña actualizada correctamente")
