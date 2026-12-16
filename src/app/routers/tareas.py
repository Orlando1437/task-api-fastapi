from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.responses import ApiResponse, ok
from app.dependencies.auth import get_usuario_actual
from app.dependencies.database import get_db
from app.models.usuario import Usuario
from app.schemas.tarea import EstadoTarea, EstadoUpdate, Prioridad, ResumenOut, TareaCreate, TareaUpdate
from app.services import tarea_service
from app.services.tarea_service import Orden
from app.utils.pagination import PaginationParams, paginated_result

router = APIRouter(prefix="/api/tareas", tags=["Tareas"])

_MENSAJES_ESTADO = {
    "PENDIENTE": "Tarea marcada como pendiente",
    "EN_PROGRESO": "Tarea en progreso",
    "COMPLETADA": "Tarea completada",
    "ANULADA": "Tarea anulada",
}


@router.get(
    "",
    response_model=ApiResponse,
    summary="Listar mis tareas",
    description="Lista paginada de las tareas del usuario. Las anuladas solo aparecen si se filtra `estado=ANULADA`.",
)
def listar(
    pag: PaginationParams = Depends(),
    estado: EstadoTarea | None = Query(None),
    prioridad: Prioridad | None = Query(None),
    buscar: str | None = Query(None, max_length=100, description="Texto en el título o la descripción"),
    vencidas: bool = Query(False, description="Solo pendientes o en progreso con la fecha límite pasada"),
    orden: Orden = Query("recientes"),
    usuario: Usuario = Depends(get_usuario_actual),
    db: Session = Depends(get_db),
):
    items, total = tarea_service.listar(
        db, usuario, pag.limit, pag.offset, estado, prioridad, buscar, vencidas, orden
    )
    datos = [tarea_service.a_salida(t) for t in items]
    return ok(paginated_result(datos, total, pag.limit, pag.offset))


@router.get(
    "/resumen",
    response_model=ApiResponse,
    summary="Resumen de mis tareas",
    description="Cuántas tareas hay por estado y cuántas están vencidas.",
)
def resumen(usuario: Usuario = Depends(get_usuario_actual), db: Session = Depends(get_db)):
    return ok(ResumenOut(**tarea_service.resumen(db, usuario)))


@router.get(
    "/{id_tarea}",
    response_model=ApiResponse,
    summary="Ver tarea",
    description="Datos de una tarea del usuario.",
)
def obtener(id_tarea: int, usuario: Usuario = Depends(get_usuario_actual), db: Session = Depends(get_db)):
    return ok(tarea_service.a_salida(tarea_service.obtener(db, usuario, id_tarea)))


@router.post(
    "",
    status_code=201,
    response_model=ApiResponse,
    summary="Crear tarea",
    description="Crea una tarea en estado PENDIENTE.",
)
def crear(datos: TareaCreate, usuario: Usuario = Depends(get_usuario_actual), db: Session = Depends(get_db)):
    tarea = tarea_service.crear(db, usuario, datos)
    return ok(tarea_service.a_salida(tarea), "Tarea creada correctamente")


@router.put(
    "/{id_tarea}",
    response_model=ApiResponse,
    summary="Editar tarea",
    description="Reemplaza título, descripción, prioridad y fecha límite. No se puede editar una tarea anulada.",
)
def actualizar(
    id_tarea: int,
    datos: TareaUpdate,
    usuario: Usuario = Depends(get_usuario_actual),
    db: Session = Depends(get_db),
):
    tarea = tarea_service.actualizar(db, usuario, id_tarea, datos)
    return ok(tarea_service.a_salida(tarea), "Tarea actualizada correctamente")


@router.patch(
    "/{id_tarea}/estado",
    response_model=ApiResponse,
    summary="Cambiar estado",
    description=(
        "PENDIENTE, EN_PROGRESO, COMPLETADA o ANULADA. Anular reemplaza al borrado: la tarea deja de "
        "aparecer en la lista, pero se puede reactivar."
    ),
)
def cambiar_estado(
    id_tarea: int,
    datos: EstadoUpdate,
    usuario: Usuario = Depends(get_usuario_actual),
    db: Session = Depends(get_db),
):
    tarea = tarea_service.cambiar_estado(db, usuario, id_tarea, datos.estado)
    return ok(tarea_service.a_salida(tarea), _MENSAJES_ESTADO[datos.estado])
