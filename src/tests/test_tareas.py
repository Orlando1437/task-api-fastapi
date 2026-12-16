from datetime import timedelta

import pytest

from app.services.tarea_service import hoy
from tests.conftest import es_problema


def _crear(api, titulo="Preparar la presentación", **extra):
    return api.post("/api/tareas", json={"titulo": titulo, **extra})["data"]


def test_crear_tarea(ana):
    r = ana.post("/api/tareas", json={
        "titulo": "  Preparar   la presentación ", "descripcion": "  ", "prioridad": "ALTA",
        "fecha_limite": "2030-01-15",
    })
    assert r["message"] == "Tarea creada correctamente"
    tarea = r["data"]
    assert tarea["titulo"] == "Preparar la presentación"
    assert tarea["descripcion"] is None  # vacía se guarda como null
    assert tarea["estado"] == "PENDIENTE"
    assert tarea["prioridad"] == "ALTA"
    assert tarea["fecha_limite"] == "2030-01-15"
    assert tarea["vencida"] is False
    assert tarea["fecha_completada"] is None


def test_prioridad_por_defecto_media(ana):
    assert _crear(ana)["prioridad"] == "MEDIA"


@pytest.mark.parametrize("datos", [
    {"titulo": ""}, {"titulo": "   "}, {"titulo": "x" * 151},
    {"titulo": "Ok", "prioridad": "URGENTE"}, {"titulo": "Ok", "fecha_limite": "31/12/2026"},
])
def test_crear_datos_invalidos(ana, datos):
    r = ana.client.post("/api/tareas", headers=ana.headers, json=datos)
    es_problema(r, 422, "datos-invalidos")


def test_listar_solo_mis_tareas(ana, luis):
    _crear(ana, "De Ana")
    _crear(luis, "De Luis")
    datos = ana.get("/api/tareas")["data"]
    assert datos["total"] == 1
    assert [t["titulo"] for t in datos["items"]] == ["De Ana"]


def test_no_puedo_ver_ni_cambiar_tareas_ajenas(ana, luis):
    tarea = _crear(luis, "Secreta")
    for metodo, url, cuerpo in [
        ("GET", f"/api/tareas/{tarea['id']}", None),
        ("PUT", f"/api/tareas/{tarea['id']}", {"titulo": "Hackeada"}),
        ("PATCH", f"/api/tareas/{tarea['id']}/estado", {"estado": "ANULADA"}),
    ]:
        r = ana.client.request(metodo, url, headers=ana.headers, json=cuerpo)
        # Igual que si no existiera: no se revela que la tarea existe.
        es_problema(r, 404, "tarea-no-encontrada")
    assert luis.get(f"/api/tareas/{tarea['id']}")["data"]["titulo"] == "Secreta"


def test_tarea_inexistente(ana):
    r = ana.client.get("/api/tareas/999999", headers=ana.headers)
    cuerpo = es_problema(r, 404, "tarea-no-encontrada")
    assert cuerpo["instance"] == "/api/tareas/999999"


def test_editar(ana):
    tarea = _crear(ana)
    editada = ana.put(f"/api/tareas/{tarea['id']}", json={
        "titulo": "Nuevo título", "descripcion": "Detalle", "prioridad": "BAJA", "fecha_limite": None,
    })["data"]
    assert editada["titulo"] == "Nuevo título"
    assert editada["descripcion"] == "Detalle"
    assert editada["prioridad"] == "BAJA"


def test_ciclo_de_estados(ana):
    tarea = _crear(ana)
    r = ana.patch(f"/api/tareas/{tarea['id']}/estado", json={"estado": "EN_PROGRESO"})
    assert r["message"] == "Tarea en progreso"

    completada = ana.patch(f"/api/tareas/{tarea['id']}/estado", json={"estado": "COMPLETADA"})["data"]
    assert completada["fecha_completada"] is not None

    reabierta = ana.patch(f"/api/tareas/{tarea['id']}/estado", json={"estado": "PENDIENTE"})["data"]
    assert reabierta["fecha_completada"] is None


def test_anular_reemplaza_al_borrado(ana):
    tarea = _crear(ana)
    ana.patch(f"/api/tareas/{tarea['id']}/estado", json={"estado": "ANULADA"})
    assert ana.get("/api/tareas")["data"]["total"] == 0
    assert ana.get("/api/tareas", params={"estado": "ANULADA"})["data"]["total"] == 1

    r = ana.client.put(f"/api/tareas/{tarea['id']}", headers=ana.headers, json={"titulo": "Otra"})
    es_problema(r, 409, "tarea-anulada")

    ana.patch(f"/api/tareas/{tarea['id']}/estado", json={"estado": "PENDIENTE"})
    assert ana.get("/api/tareas")["data"]["total"] == 1


def test_no_hay_delete(ana):
    tarea = _crear(ana)
    r = ana.client.delete(f"/api/tareas/{tarea['id']}", headers=ana.headers)
    assert r.status_code == 405


def test_filtros(ana):
    _crear(ana, "Comprar laptop", prioridad="ALTA")
    _crear(ana, "Llamar al proveedor", descripcion="Preguntar por la laptop")
    tercera = _crear(ana, "Ordenar archivos", prioridad="BAJA")
    ana.patch(f"/api/tareas/{tercera['id']}/estado", json={"estado": "COMPLETADA"})

    assert ana.get("/api/tareas", params={"prioridad": "ALTA"})["data"]["total"] == 1
    assert ana.get("/api/tareas", params={"estado": "COMPLETADA"})["data"]["total"] == 1
    assert ana.get("/api/tareas", params={"buscar": "LAPTOP"})["data"]["total"] == 2  # título o descripción


def test_vencidas(ana):
    ayer = (hoy() - timedelta(days=1)).isoformat()
    vencida = _crear(ana, "Atrasada", fecha_limite=ayer)
    assert vencida["vencida"] is True
    completada = _crear(ana, "Atrasada pero hecha", fecha_limite=ayer)
    completada = ana.patch(f"/api/tareas/{completada['id']}/estado", json={"estado": "COMPLETADA"})["data"]
    assert completada["vencida"] is False
    _crear(ana, "Con tiempo", fecha_limite=(hoy() + timedelta(days=3)).isoformat())

    datos = ana.get("/api/tareas", params={"vencidas": True})["data"]
    assert [t["titulo"] for t in datos["items"]] == ["Atrasada"]


def test_orden(ana):
    _crear(ana, "Sin fecha", prioridad="BAJA")
    _crear(ana, "Lejana", fecha_limite="2031-01-01", prioridad="ALTA")
    _crear(ana, "Cercana", fecha_limite="2030-01-01")

    por_fecha = [t["titulo"] for t in ana.get("/api/tareas", params={"orden": "fecha_limite"})["data"]["items"]]
    assert por_fecha == ["Cercana", "Lejana", "Sin fecha"]

    por_prioridad = [t["prioridad"] for t in ana.get("/api/tareas", params={"orden": "prioridad"})["data"]["items"]]
    assert por_prioridad == ["ALTA", "MEDIA", "BAJA"]

    recientes = [t["titulo"] for t in ana.get("/api/tareas")["data"]["items"]]
    assert recientes == ["Cercana", "Lejana", "Sin fecha"]


def test_paginacion(ana):
    for i in range(5):
        _crear(ana, f"Tarea {i}")
    datos = ana.get("/api/tareas", params={"limit": 2, "offset": 2})["data"]
    assert datos["total"] == 5
    assert len(datos["items"]) == 2
    assert datos["limit"] == 2 and datos["offset"] == 2


def test_resumen(ana, luis):
    ayer = (hoy() - timedelta(days=1)).isoformat()
    _crear(ana, "Pendiente vencida", fecha_limite=ayer)
    en_progreso = _crear(ana, "En progreso")
    ana.patch(f"/api/tareas/{en_progreso['id']}/estado", json={"estado": "EN_PROGRESO"})
    hecha = _crear(ana, "Hecha")
    ana.patch(f"/api/tareas/{hecha['id']}/estado", json={"estado": "COMPLETADA"})
    anulada = _crear(ana, "Anulada")
    ana.patch(f"/api/tareas/{anulada['id']}/estado", json={"estado": "ANULADA"})
    _crear(luis, "De Luis")

    assert ana.get("/api/tareas/resumen")["data"] == {
        "pendientes": 1, "en_progreso": 1, "completadas": 1, "vencidas": 1, "total": 3,
    }
