"""Las pruebas usan la base taskdb_test (nunca la de trabajo) y deshacen todo al terminar cada una."""

import os
from pathlib import Path

from dotenv import dotenv_values

_SRC = Path(__file__).resolve().parents[1]
_ENV = dotenv_values(_SRC / ".env")

# Antes de importar la app: apuntar DATABASE_URL a la base de pruebas.
_url = os.environ.get("TEST_DATABASE_URL")
if not _url:
    _base = _ENV.get("DATABASE_URL")
    if not _base:
        raise RuntimeError("Define TEST_DATABASE_URL o DATABASE_URL en src/.env (ver .env.example)")
    _servidor, _resto = _base.rsplit("/", 1)
    _url = f"{_servidor}/taskdb_test" + ("?" + _resto.split("?", 1)[1] if "?" in _resto else "")
if not _url.rsplit("/", 1)[-1].split("?")[0].endswith("_test"):
    raise RuntimeError("Las pruebas solo corren contra una base cuyo nombre termine en _test")
os.environ["DATABASE_URL"] = _url
os.environ.setdefault("JWT_SECRET", _ENV.get("JWT_SECRET") or "clave-solo-para-pruebas-con-mas-de-32-caracteres")
os.environ["LOGIN_MAX_INTENTOS"] = "3"
os.environ["LOGIN_BLOQUEO_MINUTOS"] = "15"

import pytest  # noqa: E402
from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402

from app.core.database import engine  # noqa: E402
from app.dependencies.database import get_db  # noqa: E402
from app.main import app  # noqa: E402

PASSWORD = "clave-de-prueba-1"


@pytest.fixture(scope="session", autouse=True)
def _base_de_pruebas():
    """Recrea las tablas con las migraciones (así también se prueban)."""
    cfg = Config(str(_SRC / "alembic.ini"))
    command.downgrade(cfg, "base")
    command.upgrade(cfg, "head")


@pytest.fixture
def db():
    conexion = engine.connect()
    transaccion = conexion.begin()
    sesion = Session(
        bind=conexion,
        join_transaction_mode="create_savepoint",
        autoflush=False,
        expire_on_commit=False,
    )
    yield sesion
    sesion.close()
    transaccion.rollback()
    conexion.close()


@pytest.fixture
def client(db):
    def _get_db():
        yield db

    app.dependency_overrides[get_db] = _get_db
    with TestClient(app, raise_server_exceptions=False) as c:
        yield c
    app.dependency_overrides.clear()


@pytest.fixture
def registrar(client):
    def _registrar(usuario="ana", email=None, nombre="Ana Quispe", password=PASSWORD, esperado=201):
        r = client.post("/api/auth/registro", json={
            "usuario": usuario, "email": email or f"{usuario}@correo.com", "nombre": nombre, "password": password,
        })
        assert r.status_code == esperado, r.text
        return r.json()

    return _registrar


@pytest.fixture
def login(client):
    def _login(usuario="ana", password=PASSWORD, esperado=200):
        r = client.post("/api/auth/login", json={"usuario": usuario, "password": password})
        assert r.status_code == esperado, r.text
        return r.json()["data"]["token"] if esperado == 200 else r

    return _login


class Api:
    """Cliente con token: api.post("/api/tareas", json=...) y verifica el código esperado."""

    def __init__(self, client, token):
        self.client = client
        self.headers = {"Authorization": f"Bearer {token}"}

    def _llamar(self, metodo, url, esperado, **kw):
        r = self.client.request(metodo, url, headers=self.headers, **kw)
        assert r.status_code == esperado, f"{metodo} {url} -> {r.status_code}: {r.text}"
        return r.json()

    def get(self, url, esperado=200, **kw):
        return self._llamar("GET", url, esperado, **kw)

    def post(self, url, esperado=201, **kw):
        return self._llamar("POST", url, esperado, **kw)

    def put(self, url, esperado=200, **kw):
        return self._llamar("PUT", url, esperado, **kw)

    def patch(self, url, esperado=200, **kw):
        return self._llamar("PATCH", url, esperado, **kw)


@pytest.fixture
def ana(client, registrar, login):
    registrar("ana")
    return Api(client, login("ana"))


@pytest.fixture
def luis(client, registrar, login):
    registrar("luis", nombre="Luis Rojas")
    return Api(client, login("luis"))


def es_problema(r, status: int, codigo: str) -> dict:
    """Verifica que la respuesta sea un error RFC 9457 con ese código."""
    assert r.status_code == status, r.text
    assert r.headers["content-type"].startswith("application/problem+json")
    cuerpo = r.json()
    assert cuerpo["status"] == status
    assert cuerpo["type"].endswith(f"#{codigo}")
    assert cuerpo["success"] is False
    assert cuerpo["detail"] == cuerpo["message"]
    return cuerpo
