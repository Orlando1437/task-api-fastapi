import re
from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

_USUARIO = re.compile(r"^[a-z0-9_.]{3,50}$")


def _validar_password(valor: str) -> str:
    if len(valor) < 8:
        raise ValueError("La contraseña debe tener al menos 8 caracteres.")
    if len(valor.encode("utf-8")) > 72:  # límite de bcrypt
        raise ValueError("La contraseña es demasiado larga (máximo 72 bytes).")
    if valor.isdigit() or valor.isalpha():
        raise ValueError("La contraseña debe combinar letras con números o símbolos.")
    return valor


class RegistroCreate(BaseModel):
    usuario: str = Field(examples=["jean.solis"], description="3 a 50 caracteres: letras minúsculas, números, punto o guion bajo.")
    email: EmailStr
    nombre: str = Field(min_length=2, max_length=100, examples=["Jean Solis"])
    password: str = Field(examples=["clave-segura-1"])

    @field_validator("usuario", mode="before")
    @classmethod
    def _usuario(cls, valor: str) -> str:
        valor = str(valor).strip().lower()
        if not _USUARIO.match(valor):
            raise ValueError("Usa de 3 a 50 caracteres: letras minúsculas, números, punto o guion bajo.")
        return valor

    @field_validator("email")
    @classmethod
    def _email(cls, valor: str) -> str:
        return valor.lower()

    @field_validator("nombre")
    @classmethod
    def _nombre(cls, valor: str) -> str:
        return " ".join(valor.split())

    @field_validator("password")
    @classmethod
    def _password(cls, valor: str) -> str:
        return _validar_password(valor)


class LoginRequest(BaseModel):
    usuario: str = Field(min_length=1, max_length=150, description="Nombre de usuario o correo.")
    password: str = Field(min_length=1, max_length=200)


class UsuarioOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    usuario: str
    email: str
    nombre: str
    fecha_registro: datetime


class TokenOut(BaseModel):
    token: str
    tipo: str = "bearer"
    expira_en: int = Field(description="Segundos hasta que vence el token.")
    usuario: UsuarioOut


class PasswordUpdate(BaseModel):
    password_actual: str = Field(min_length=1, max_length=200)
    password_nueva: str

    @field_validator("password_nueva")
    @classmethod
    def _password(cls, valor: str) -> str:
        return _validar_password(valor)
