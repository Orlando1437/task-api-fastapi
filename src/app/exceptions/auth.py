from app.exceptions.base import AppException, ConflictException


class NoAutenticadoException(AppException):
    http_status = 401
    codigo = "no-autenticado"
    titulo = "No autenticado"
    mensaje = "Inicia sesión para continuar."
    headers = {"WWW-Authenticate": "Bearer"}


class TokenInvalidoException(NoAutenticadoException):
    codigo = "token-invalido"
    titulo = "Sesión inválida o vencida"
    mensaje = "Tu sesión venció o no es válida. Vuelve a iniciar sesión."


class CredencialesInvalidasException(NoAutenticadoException):
    codigo = "credenciales-invalidas"
    titulo = "Usuario o contraseña incorrectos"
    mensaje = "Usuario o contraseña incorrectos."


class UsuarioBloqueadoException(AppException):
    http_status = 429
    codigo = "usuario-bloqueado"
    titulo = "Usuario bloqueado temporalmente"

    def __init__(self, minutos: int):
        super().__init__(
            f"Demasiados intentos fallidos. Intenta de nuevo en {minutos} minuto{'s' if minutos != 1 else ''}.",
            {"minutos": minutos},
        )
        self.headers = {"Retry-After": str(minutos * 60)}


class UsuarioDuplicadoException(ConflictException):
    codigo = "usuario-duplicado"
    titulo = "Usuario ya registrado"

    def __init__(self, campo: str):
        texto = "ese nombre de usuario" if campo == "usuario" else "ese correo"
        super().__init__(f"Ya existe una cuenta con {texto}.", {"campo": campo})
