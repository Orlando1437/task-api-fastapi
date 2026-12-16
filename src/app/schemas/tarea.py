from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

Prioridad = Literal["BAJA", "MEDIA", "ALTA"]
EstadoTarea = Literal["PENDIENTE", "EN_PROGRESO", "COMPLETADA", "ANULADA"]


class _TareaBase(BaseModel):
    titulo: str = Field(min_length=1, max_length=150, examples=["Preparar la presentación"])
    descripcion: str | None = Field(default=None, max_length=5000)
    prioridad: Prioridad = "MEDIA"
    fecha_limite: date | None = Field(default=None, examples=["2026-12-31"])

    @field_validator("titulo")
    @classmethod
    def _titulo(cls, valor: str) -> str:
        valor = " ".join(valor.split())
        if not valor:
            raise ValueError("El título no puede estar vacío.")
        return valor

    @field_validator("descripcion")
    @classmethod
    def _descripcion(cls, valor: str | None) -> str | None:
        valor = (valor or "").strip()
        return valor or None


class TareaCreate(_TareaBase):
    pass


class TareaUpdate(_TareaBase):
    """Reemplaza los datos de la tarea (PUT). El estado se cambia con PATCH /estado."""


class EstadoUpdate(BaseModel):
    estado: EstadoTarea


class TareaOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    titulo: str
    descripcion: str | None
    prioridad: str
    estado: str
    fecha_limite: date | None
    vencida: bool = Field(description="true si tiene fecha límite pasada y no está completada ni anulada.")
    fecha_completada: datetime | None
    fecha_registro: datetime
    fecha_actualizacion: datetime


class ResumenOut(BaseModel):
    pendientes: int
    en_progreso: int
    completadas: int
    vencidas: int = Field(description="Pendientes o en progreso con la fecha límite pasada.")
    total: int = Field(description="Todas las tareas sin contar las anuladas.")
