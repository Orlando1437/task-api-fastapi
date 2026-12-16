from datetime import date, datetime

from sqlalchemy import CheckConstraint, Date, DateTime, ForeignKey, Index, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base

ESTADOS_TAREA = ("PENDIENTE", "EN_PROGRESO", "COMPLETADA", "ANULADA")
PRIORIDADES = ("BAJA", "MEDIA", "ALTA")


class Tarea(Base):
    """Tarea de un usuario. Nada se borra: una tarea eliminada queda ANULADA."""

    __tablename__ = "tareas"
    __table_args__ = (
        CheckConstraint("estado IN ('PENDIENTE', 'EN_PROGRESO', 'COMPLETADA', 'ANULADA')", name="estado"),
        CheckConstraint("prioridad IN ('BAJA', 'MEDIA', 'ALTA')", name="prioridad"),
        # La lista de un usuario se filtra casi siempre por estado.
        Index("ix_tareas_id_usuario_estado", "id_usuario", "estado"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    id_usuario: Mapped[int] = mapped_column(ForeignKey("usuarios.id"))
    titulo: Mapped[str] = mapped_column(String(150))
    descripcion: Mapped[str | None] = mapped_column(Text)
    prioridad: Mapped[str] = mapped_column(String(10), default="MEDIA", server_default="MEDIA")
    estado: Mapped[str] = mapped_column(String(15), default="PENDIENTE", server_default="PENDIENTE")
    fecha_limite: Mapped[date | None] = mapped_column(Date)
    fecha_completada: Mapped[datetime | None] = mapped_column(DateTime)
    fecha_registro: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    fecha_actualizacion: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now()
    )
