# task-api-fastapi

API de tareas personales (v2): FastAPI + SQLAlchemy 2.0 + Alembic + MySQL 8.4 + JWT. Proyecto de portafolio personal.
Backend de la app `task-app-flutter`. La v1 (sin login, create_all) se reescribió completa en dic-2026.

## Estructura (misma convención que kta_yl / APIs del usuario)
- `src/app/`: `core/` (config os.getenv, database + `ahora_utc()`, responses ok/problema, security bcrypt+JWT),
  `dependencies/` (get_db, get_usuario_actual), `exceptions/` (base, auth, tareas, handlers), `models/`, `schemas/`,
  `routers/` (auth, tareas), `services/` (auth_service, tarea_service), `utils/pagination.py`. Sin `__init__.py`.
- Rutas `/api/<recurso>`; endpoints `def` síncronos; sin DELETE (tareas `ANULADA` vía `PATCH /{id}/estado`).
- Éxito `{success, message, data}`. Errores RFC 9457 (`type` = `ERRORES_URL_BASE#<codigo>`). Código nuevo → sección en `docs/errores.md`.
- Textos para el usuario en español con tildes; identificadores sin tildes.

## Cuidado con MySQL
- `ahora_utc()` trunca microsegundos: DATETIME redondea fracciones (causaba "16 minutos" en vez de 15).
- CHECK violado = `OperationalError` 3819 en PyMySQL → `operational_error_handler`.
- El índice `ix_tareas_id_usuario_estado` sostiene la FK: no se puede borrar suelto (el downgrade borra la tabla).
- Nombre de restricción se saca del mensaje con regex (`uq_|fk_|ck_`).

## Docker (puertos con la skill puertos-docker: 8000 = kta_yl-api, 3306-3309 ocupados)
- `docker compose up -d --build` → `task-api` :8025, `task-db` :3310. `.env` raíz: DB_*, DB_ROOT_PASSWORD, JWT_SECRET.
- Usuario de prueba local: `demo` / `demo-clave-1` (solo en la base local de Docker).

## Pruebas (desde src/, venv en la raíz .venv)
- Base `taskdb_test` (crear como root y dar GRANT a `task`).
- `..\.venv\Scripts\python -m pytest` · `..\.venv\Scripts\python -m pyflakes app migraciones tests` · `alembic check`.
- conftest fuerza `LOGIN_MAX_INTENTOS=3`; fixtures `ana`/`luis` (clase `Api` con token) y `es_problema(r, status, codigo)`.
