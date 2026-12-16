from app.exceptions.base import AppException, NotFoundException


class TareaNotFoundException(NotFoundException):
    codigo = "tarea-no-encontrada"
    titulo = "Tarea no encontrada"

    def __init__(self, id_tarea: int):
        super().__init__(f"La tarea {id_tarea} no existe.")


class TareaAnuladaException(AppException):
    http_status = 409
    codigo = "tarea-anulada"
    titulo = "Tarea anulada"
    mensaje = "La tarea está anulada: reactívala (cambia su estado) antes de editarla."
