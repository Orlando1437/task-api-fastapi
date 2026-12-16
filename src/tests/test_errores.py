"""El manejador de IntegrityError con errores reales de MySQL."""
import json

import pytest
from sqlalchemy.exc import IntegrityError, OperationalError
from starlette.requests import Request

from app.exceptions.handlers import integrity_error_handler, operational_error_handler
from app.models.tarea import Tarea
from app.models.usuario import Usuario


def _request() -> Request:
    return Request({"type": "http", "method": "POST", "path": "/api/prueba", "headers": []})


def _error_de(db, *objetos, tipo=IntegrityError):
    with pytest.raises(tipo) as error:
        db.add_all(objetos)
        db.flush()
    db.rollback()
    return error.value


def _usuario(nombre="ana") -> Usuario:
    return Usuario(usuario=nombre, email=f"{nombre}@correo.com", nombre="Ana", password_hash="x")


def _cuerpo(respuesta) -> dict:
    return json.loads(respuesta.body)


def test_unique_de_mysql(db):
    db.add(_usuario())
    db.commit()
    cuerpo = _cuerpo(integrity_error_handler(_request(), _error_de(db, _usuario())))
    assert cuerpo["status"] == 409
    assert cuerpo["detail"] == "Ya existe un registro con esos datos."
    assert cuerpo["data"]["restriccion"] in ("uq_usuarios_usuario", "uq_usuarios_email")


def test_foreign_key_de_mysql(db):
    error = _error_de(db, Tarea(id_usuario=999999, titulo="Sin dueño"))
    cuerpo = _cuerpo(integrity_error_handler(_request(), error))
    assert cuerpo["data"]["restriccion"] == "fk_tareas_id_usuario"
    assert cuerpo["detail"] == "El registro relacionado no existe o no se puede usar."


def test_check_de_mysql(db):
    """PyMySQL informa los CHECK violados como OperationalError (código 3819), no IntegrityError."""
    db.add(_usuario())
    db.commit()
    usuario = db.query(Usuario).filter_by(usuario="ana").one()
    error = _error_de(db, Tarea(id_usuario=usuario.id, titulo="Mala", estado="BORRADA"), tipo=OperationalError)
    respuesta = operational_error_handler(_request(), error)
    assert respuesta.status_code == 409
    cuerpo = _cuerpo(respuesta)
    assert cuerpo["data"]["restriccion"] == "ck_tareas_estado"
    assert cuerpo["detail"] == "Algún dato no cumple las reglas permitidas."


def test_otro_operational_error_es_500():
    error = OperationalError("SELECT 1", {}, Exception(2013, "Lost connection to MySQL server"))
    respuesta = operational_error_handler(_request(), error)
    assert respuesta.status_code == 500
    assert _cuerpo(respuesta)["type"] == "about:blank"
