# ✅ task-api-fastapi

[![CI](https://github.com/Orlando1437/task-api-fastapi/actions/workflows/ci.yml/badge.svg)](https://github.com/Orlando1437/task-api-fastapi/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/Python-3.12+-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![MySQL](https://img.shields.io/badge/MySQL-8.4-4479A1?logo=mysql&logoColor=white)
![JWT](https://img.shields.io/badge/Auth-JWT-000000?logo=jsonwebtokens&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-2496ED?logo=docker&logoColor=white)

API REST de **gestión de tareas personales**: cada usuario se registra, inicia sesión con **JWT** y administra sus tareas (prioridad, fecha límite, estados, vencidas y resumen). Es el backend de la app móvil **[task-app-flutter](https://github.com/Orlando1437/task-app-flutter)**.

> *Personal task management REST API — FastAPI, MySQL, JWT auth with brute-force lockout, RFC 9457 errors, Alembic migrations, 50 tests and CI.*

---

## ✨ Qué incluye

- **Autenticación JWT**: registro, login con usuario **o** correo, `GET /me` y cambio de contraseña. Contraseñas con **bcrypt**.
- **Protección contra fuerza bruta**: tras 5 intentos fallidos seguidos, la cuenta se bloquea 15 minutos (`429` + `Retry-After`).
- **Aislamiento entre usuarios**: nadie ve ni modifica tareas ajenas (una tarea ajena responde `404`, igual que una inexistente).
- **Tareas** con prioridad (`BAJA`/`MEDIA`/`ALTA`), fecha límite, estados (`PENDIENTE` → `EN_PROGRESO` → `COMPLETADA`) y cálculo de **vencidas** según la zona horaria del negocio.
- **Sin borrado físico**: eliminar = **anular** (se puede reactivar).
- Lista paginada con filtros (estado, prioridad, texto, vencidas) y orden (recientes, fecha límite, prioridad), y un **resumen** por estado.
- **Errores RFC 9457** (`application/problem+json`) con mensajes en español ([lista](docs/errores.md)).
- **Alembic** para las migraciones, **50 pruebas** contra MySQL real y **CI** en GitHub Actions.

## 🚀 Levantarlo con Docker

```powershell
git clone https://github.com/Orlando1437/task-api-fastapi.git
cd task-api-fastapi
copy .env.example .env          # cambia las claves y JWT_SECRET
docker compose up -d --build
```

- Documentación interactiva: **http://localhost:8025/docs** (botón **Authorize** para pegar el token)
- Estado: http://localhost:8025/health

| Servicio | Contenedor | Puerto en tu PC |
|---|---|---|
| API (FastAPI) | `task-api` | 8025 |
| MySQL 8.4 | `task-db` | 3310 |

## 📡 Endpoints

Todas las rutas de tareas requieren `Authorization: Bearer <token>`.

| Método | Ruta | Descripción |
|---|---|---|
| `POST` | `/api/auth/registro` | Crear cuenta. |
| `POST` | `/api/auth/login` | Iniciar sesión → `token`, `expira_en` y datos del usuario. |
| `GET` | `/api/auth/me` | Mi cuenta. |
| `PATCH` | `/api/auth/password` | Cambiar contraseña. |
| `GET` | `/api/tareas` | Mis tareas: `limit`, `offset`, `estado`, `prioridad`, `buscar`, `vencidas`, `orden`. |
| `GET` | `/api/tareas/resumen` | Pendientes, en progreso, completadas, vencidas y total. |
| `GET` | `/api/tareas/{id}` | Ver una tarea. |
| `POST` | `/api/tareas` | Crear tarea. |
| `PUT` | `/api/tareas/{id}` | Editar título, descripción, prioridad y fecha límite. |
| `PATCH` | `/api/tareas/{id}/estado` | `PENDIENTE`, `EN_PROGRESO`, `COMPLETADA` o `ANULADA`. |

Ejemplo:

```powershell
# 1. Login
curl.exe -X POST http://localhost:8025/api/auth/login -H "Content-Type: application/json" `
  -d '{\"usuario\": \"demo\", \"password\": \"demo-clave-1\"}'

# 2. Crear una tarea con el token
curl.exe -X POST http://localhost:8025/api/tareas -H "Authorization: Bearer <token>" `
  -H "Content-Type: application/json" -d '{\"titulo\": \"Preparar informe\", \"prioridad\": \"ALTA\"}'
```

```json
{
  "success": true,
  "message": "Tarea creada correctamente",
  "data": {
    "id": 1, "titulo": "Preparar informe", "descripcion": null, "prioridad": "ALTA",
    "estado": "PENDIENTE", "fecha_limite": null, "vencida": false, "fecha_completada": null,
    "fecha_registro": "2026-12-16T12:50:03", "fecha_actualizacion": "2026-12-16T12:50:03"
  }
}
```

## 🧱 Estructura

```text
src/
├── app/
│   ├── main.py           # FastAPI, CORS, manejadores de errores, routers, /health
│   ├── core/             # config, base de datos, respuestas (ok / RFC 9457), seguridad (bcrypt + JWT)
│   ├── dependencies/     # get_db, get_usuario_actual (valida el token)
│   ├── exceptions/       # errores por dominio (auth, tareas) + manejadores RFC 9457
│   ├── models/           # usuarios, tareas
│   ├── schemas/          # entrada y salida (Pydantic) con validaciones
│   ├── routers/          # auth, tareas
│   ├── services/         # auth_service (login, bloqueo), tarea_service (filtros, resumen)
│   └── utils/            # paginación
├── migraciones/          # Alembic
└── tests/                # 50 pruebas
```

Detalle de las decisiones de diseño en **[COMO-FUNCIONA.md](COMO-FUNCIONA.md)**.

## ✅ Pruebas

```powershell
py -m venv .venv
.venv\Scripts\pip install -r src\requirements-dev.txt
copy src\.env.example src\.env     # misma clave de MySQL que en el .env de la raíz
# Base de pruebas (una sola vez):
docker exec task-db mysql -uroot -p<DB_ROOT_PASSWORD> -e "CREATE DATABASE taskdb_test; GRANT ALL ON taskdb_test.* TO 'task'@'%';"
cd src
..\.venv\Scripts\python -m pytest
```

Corren contra **MySQL real** (`taskdb_test`), creando las tablas con las migraciones; cada prueba deshace sus cambios. En CI se prueban con Python 3.12, 3.13 y 3.14, se revisa que modelos y migraciones coincidan (`alembic check`) y se construye la imagen Docker.

## 📜 Historial

La **v1** era una primera versión de aprendizaje: sin login (cualquiera veía y modificaba las tareas de todos), con `create_all` en lugar de migraciones y sin pruebas. La **v2** la reescribe con autenticación JWT, aislamiento por usuario, protección contra fuerza bruta, errores RFC 9457, Alembic, 50 pruebas y CI.

## 🛠️ Stack

Python · FastAPI · SQLAlchemy 2.0 · Alembic · MySQL 8.4 · PyJWT · bcrypt · Pydantic · pytest · Docker · GitHub Actions

---

Hecho por **Jean Orlando Solis** · [GitHub](https://github.com/Orlando1437)
