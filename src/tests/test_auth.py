from datetime import timedelta

import jwt
import pytest

from app.core.config import JWT_SECRET
from app.core.database import ahora_utc
from app.models.usuario import Usuario
from tests.conftest import PASSWORD, es_problema


def test_registro(registrar):
    datos = registrar("Ana.Q", email="ANA@Correo.com", nombre="  Ana   Quispe ")["data"]
    assert datos["usuario"] == "ana.q"  # se guarda en minúsculas
    assert datos["email"] == "ana@correo.com"
    assert datos["nombre"] == "Ana Quispe"
    assert "password" not in datos and "password_hash" not in datos


def test_password_se_guarda_cifrada(registrar, db):
    registrar("ana")
    usuario = db.query(Usuario).filter_by(usuario="ana").one()
    assert usuario.password_hash.startswith("$2")  # bcrypt
    assert PASSWORD not in usuario.password_hash


@pytest.mark.parametrize("campo,valor", [
    ("usuario", "a"), ("usuario", "con espacio"), ("email", "no-es-correo"),
    ("password", "corta1"), ("password", "solamenteletras"), ("password", "12345678"),
])
def test_registro_datos_invalidos(client, campo, valor):
    datos = {"usuario": "ana", "email": "ana@correo.com", "nombre": "Ana", "password": PASSWORD, campo: valor}
    cuerpo = es_problema(client.post("/api/auth/registro", json=datos), 422, "datos-invalidos")
    assert cuerpo["detail"].startswith(f"{campo}:")


def test_registro_duplicado(registrar):
    registrar("ana")
    r = registrar("ana", email="otro@correo.com", esperado=409)
    assert r["type"].endswith("#usuario-duplicado") and r["data"]["campo"] == "usuario"
    r = registrar("otra", email="ana@correo.com", esperado=409)
    assert r["data"]["campo"] == "email"


def test_login_con_usuario_o_correo(registrar, login, client):
    registrar("ana")
    for identificador in ("ana", "ANA", "ana@correo.com"):
        token = login(identificador)
        r = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
        assert r.json()["data"]["usuario"] == "ana"


def test_login_devuelve_jwt_valido(registrar, client):
    registrar("ana")
    datos = client.post("/api/auth/login", json={"usuario": "ana", "password": PASSWORD}).json()["data"]
    assert datos["tipo"] == "bearer"
    assert datos["expira_en"] == 480 * 60
    assert datos["usuario"]["usuario"] == "ana"
    contenido = jwt.decode(datos["token"], JWT_SECRET, algorithms=["HS256"])
    assert contenido["sub"] == str(datos["usuario"]["id"])


def test_mismo_error_si_no_existe_o_clave_incorrecta(registrar, login):
    registrar("ana")
    mal = es_problema(login("ana", "otra-clave-9", esperado=401), 401, "credenciales-invalidas")
    no_existe = es_problema(login("nadie", PASSWORD, esperado=401), 401, "credenciales-invalidas")
    assert mal["detail"] == no_existe["detail"]


def test_bloqueo_tras_intentos_fallidos(registrar, login, db):
    registrar("ana")
    for _ in range(3):  # LOGIN_MAX_INTENTOS = 3 en las pruebas
        login("ana", "mala-clave-1", esperado=401)

    # Ya bloqueado: ni siquiera la clave correcta entra.
    r = login("ana", PASSWORD, esperado=429)
    cuerpo = es_problema(r, 429, "usuario-bloqueado")
    assert cuerpo["data"]["minutos"] == 15
    assert r.headers["retry-after"] == "900"

    # Pasado el bloqueo, vuelve a entrar.
    usuario = db.query(Usuario).filter_by(usuario="ana").one()
    usuario.bloqueado_hasta = ahora_utc() - timedelta(seconds=1)
    db.commit()
    assert login("ana", PASSWORD)


def test_login_correcto_reinicia_intentos(registrar, login, db):
    registrar("ana")
    login("ana", "mala-clave-1", esperado=401)
    login("ana", "mala-clave-1", esperado=401)
    login("ana")
    login("ana", "mala-clave-1", esperado=401)
    login("ana", "mala-clave-1", esperado=401)
    assert login("ana")  # no se bloqueó: el login correcto reinició el contador


def test_usuario_inactivo_no_entra_ni_usa_su_token(registrar, login, client, db):
    registrar("ana")
    token = login("ana")
    db.query(Usuario).filter_by(usuario="ana").update({"estado": "INACTIVO"})
    db.commit()
    es_problema(client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"}), 401, "token-invalido")
    es_problema(login("ana", esperado=401), 401, "credenciales-invalidas")


@pytest.mark.parametrize("cabecera", [None, "Bearer token-inventado", "Basic abc"])
def test_sin_token_o_token_invalido(client, cabecera):
    headers = {"Authorization": cabecera} if cabecera else {}
    r = client.get("/api/tareas", headers=headers)
    assert r.status_code == 401
    assert r.headers["www-authenticate"] == "Bearer"
    assert r.json()["type"].rsplit("#", 1)[1] in ("no-autenticado", "token-invalido")


def test_token_vencido(registrar, client, db):
    registrar("ana")
    id_usuario = db.query(Usuario).filter_by(usuario="ana").one().id
    vencido = jwt.encode({"sub": str(id_usuario), "exp": 1}, JWT_SECRET, algorithm="HS256")
    r = client.get("/api/auth/me", headers={"Authorization": f"Bearer {vencido}"})
    es_problema(r, 401, "token-invalido")


def test_token_firmado_con_otra_clave(registrar, client, db):
    registrar("ana")
    id_usuario = db.query(Usuario).filter_by(usuario="ana").one().id
    falso = jwt.encode({"sub": str(id_usuario), "exp": 9999999999}, "x" * 40, algorithm="HS256")
    es_problema(client.get("/api/auth/me", headers={"Authorization": f"Bearer {falso}"}), 401, "token-invalido")


def test_cambiar_password(ana, login):
    ana.patch("/api/auth/password", json={"password_actual": PASSWORD, "password_nueva": "nueva-clave-2"})
    login("ana", PASSWORD, esperado=401)
    assert login("ana", "nueva-clave-2")


def test_cambiar_password_actual_incorrecta(ana):
    r = ana.client.patch("/api/auth/password", headers=ana.headers,
                         json={"password_actual": "no-es-1", "password_nueva": "nueva-clave-2"})
    cuerpo = es_problema(r, 401, "credenciales-invalidas")
    assert cuerpo["detail"] == "La contraseña actual no es correcta."
