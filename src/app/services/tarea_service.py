"""Tareas de un usuario. Cada consulta filtra por el usuario logueado: nadie ve tareas ajenas."""
from datetime import date, datetime
from typing import Literal
from zoneinfo import ZoneInfo

from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from app.core.config import APP_TIMEZONE
from app.core.database import ahora_utc
from app.exceptions.tareas import TareaAnuladaException, TareaNotFoundException
from app.models.tarea import Tarea
from app.models.usuario import Usuario
from app.schemas.tarea import TareaCreate, TareaOut, TareaUpdate

ABIERTAS = ("PENDIENTE", "EN_PROGRESO")
Orden = Literal["recientes", "fecha_limite", "prioridad"]


def hoy() -> date:
    """Fecha de hoy en la zona horaria del negocio (no la del servidor)."""
    return datetime.now(ZoneInfo(APP_TIMEZONE)).date()


def listar(
    db: Session,
    usuario: Usuario,
    limit: int,
    offset: int,
    estado: str | None = None,
    prioridad: str | None = None,
    buscar: str | None = None,
    vencidas: bool = False,
    orden: Orden = "recientes",
) -> tuple[list[Tarea], int]:
    filtro = select(Tarea).where(Tarea.id_usuario == usuario.id)
    # Las anuladas solo aparecen si se piden expresamente.
    filtro = filtro.where(Tarea.estado == estado) if estado else filtro.where(Tarea.estado != "ANULADA")
    if prioridad:
        filtro = filtro.where(Tarea.prioridad == prioridad)
    if buscar:
        patron = f"%{buscar.strip()}%"
        filtro = filtro.where(Tarea.titulo.ilike(patron) | Tarea.descripcion.ilike(patron))
    if vencidas:
        filtro = filtro.where(Tarea.estado.in_(ABIERTAS), Tarea.fecha_limite < hoy())

    total = db.scalar(select(func.count()).select_from(filtro.subquery()))
    items = db.scalars(filtro.order_by(*_orden(orden)).limit(limit).offset(offset)).all()
    return list(items), total


def obtener(db: Session, usuario: Usuario, id_tarea: int) -> Tarea:
    tarea = db.scalar(select(Tarea).where(Tarea.id == id_tarea, Tarea.id_usuario == usuario.id))
    if tarea is None:
        # Una tarea de otro usuario responde igual que una inexistente: no se revela que existe.
        raise TareaNotFoundException(id_tarea)
    return tarea


def crear(db: Session, usuario: Usuario, datos: TareaCreate) -> Tarea:
    tarea = Tarea(id_usuario=usuario.id, **datos.model_dump())
    db.add(tarea)
    db.commit()
    db.refresh(tarea)
    return tarea


def actualizar(db: Session, usuario: Usuario, id_tarea: int, datos: TareaUpdate) -> Tarea:
    tarea = obtener(db, usuario, id_tarea)
    if tarea.estado == "ANULADA":
        raise TareaAnuladaException()
    for campo, valor in datos.model_dump().items():
        setattr(tarea, campo, valor)
    db.commit()
    db.refresh(tarea)
    return tarea


def cambiar_estado(db: Session, usuario: Usuario, id_tarea: int, estado: str) -> Tarea:
    tarea = obtener(db, usuario, id_tarea)
    if tarea.estado != estado:
        tarea.estado = estado
        tarea.fecha_completada = ahora_utc() if estado == "COMPLETADA" else None
        db.commit()
        db.refresh(tarea)
    return tarea


def resumen(db: Session, usuario: Usuario) -> dict:
    por_estado = dict(
        db.execute(
            select(Tarea.estado, func.count())
            .where(Tarea.id_usuario == usuario.id, Tarea.estado != "ANULADA")
            .group_by(Tarea.estado)
        ).all()
    )
    vencidas = db.scalar(
        select(func.count()).where(
            Tarea.id_usuario == usuario.id, Tarea.estado.in_(ABIERTAS), Tarea.fecha_limite < hoy()
        )
    )
    return {
        "pendientes": por_estado.get("PENDIENTE", 0),
        "en_progreso": por_estado.get("EN_PROGRESO", 0),
        "completadas": por_estado.get("COMPLETADA", 0),
        "vencidas": vencidas,
        "total": sum(por_estado.values()),
    }


def a_salida(tarea: Tarea) -> TareaOut:
    vencida = tarea.estado in ABIERTAS and tarea.fecha_limite is not None and tarea.fecha_limite < hoy()
    datos = {campo: getattr(tarea, campo) for campo in TareaOut.model_fields if campo != "vencida"}
    return TareaOut(**datos, vencida=vencida)


def _orden(orden: Orden):
    if orden == "fecha_limite":
        # Primero las que tienen fecha (la más cercana arriba); las sin fecha al final.
        return (Tarea.fecha_limite.is_(None), Tarea.fecha_limite, Tarea.id.desc())
    if orden == "prioridad":
        peso = case({"ALTA": 0, "MEDIA": 1, "BAJA": 2}, value=Tarea.prioridad)
        return (peso, Tarea.id.desc())
    return (Tarea.id.desc(),)
