# Cómo funciona `task-api-fastapi`

Guía para entender el proyecto por dentro (y poder explicarlo en una entrevista).

## 1. Capas

| Capa | Responsabilidad |
|---|---|
| `routers/` | Reciben la petición, validan con los schemas y llaman al service. Sin lógica de negocio. |
| `services/` | La lógica: login, bloqueo, filtros, cambio de estado, resumen. |
| `schemas/` | Validación de entrada (Pydantic) y forma de la salida. |
| `models/` + `migraciones/` | Tablas con SQLAlchemy 2.0; los cambios se hacen con Alembic. |
| `dependencies/` | `get_db` (sesión por petición) y `get_usuario_actual` (valida el token). |
| `exceptions/` | Una excepción por caso de error y los manejadores que las convierten a RFC 9457. |

## 2. Autenticación con JWT

1. `POST /api/auth/login` verifica la contraseña con **bcrypt** y genera un **JWT** firmado con HS256 (`core/security.py`). Contiene `sub` (id del usuario), `iat` y `exp`.
2. El cliente lo envía en cada petición: `Authorization: Bearer <token>`.
3. `get_usuario_actual` verifica la firma y la fecha de vencimiento, y **además busca al usuario en la base**: si fue desactivado, su token deja de servir aunque no haya vencido.

Decisiones:

- **`JWT_SECRET` obligatorio y de al menos 32 caracteres**: la app no arranca sin él (no hay un valor por defecto inseguro).
- `HTTPBearer(auto_error=False)`: si falta el token, se responde con el error propio (RFC 9457 + cabecera `WWW-Authenticate: Bearer`) en vez del mensaje genérico de FastAPI.
- **Mismo mensaje** si el usuario no existe o la contraseña está mal. Además, cuando el usuario no existe se verifica igual una contraseña contra un hash falso, para que la respuesta tarde lo mismo: así no se puede averiguar qué usuarios existen midiendo el tiempo.
- `bcrypt` se usa directo (no `passlib`, que ya no se mantiene). bcrypt solo considera 72 bytes, así que el schema rechaza contraseñas más largas en vez de cortarlas en silencio.

## 3. Protección contra fuerza bruta

En la tabla `usuarios`: `intentos_fallidos` y `bloqueado_hasta`.

- Cada fallo suma 1. Al llegar a `LOGIN_MAX_INTENTOS` (5), se guarda `bloqueado_hasta = ahora + 15 min` y el contador vuelve a 0.
- Mientras está bloqueado, ni la contraseña correcta entra: responde **429** con `Retry-After`.
- Un login correcto reinicia el contador.

**Bug encontrado por las pruebas:** a veces el mensaje decía "16 minutos" en vez de 15. La causa es que el `DATETIME` de MySQL **redondea** las fracciones de segundo (12:00:00.7 se guarda como 12:00:01), así que el bloqueo quedaba guardado medio segundo más tarde. La solución fue que `ahora_utc()` trunque los microsegundos antes de calcular.

## 4. Aislamiento entre usuarios

Todas las consultas de `tarea_service` filtran por `id_usuario` del token. Si alguien pide una tarea ajena, recibe **404 "La tarea N no existe"**, igual que una que no existe. Responder 403 revelaría que esa tarea existe.

## 5. Tareas

- **Estados**: `PENDIENTE`, `EN_PROGRESO`, `COMPLETADA`, `ANULADA`. Al pasar a `COMPLETADA` se guarda `fecha_completada`; si se reabre, se limpia.
- **Sin DELETE**: "eliminar" = `ANULADA`. Las anuladas no aparecen en la lista salvo que se pidan (`estado=ANULADA`), y no se pueden editar hasta reactivarlas.
- **Vencida**: tiene fecha límite pasada y está `PENDIENTE` o `EN_PROGRESO`. "Hoy" se calcula en la zona horaria del negocio (`APP_TIMEZONE`, America/Lima), no en la del servidor (en Docker es UTC: a las 8 p. m. en Lima ya sería "mañana").
- **Orden por fecha límite** con las tareas sin fecha al final: `ORDER BY fecha_limite IS NULL, fecha_limite` (en MySQL los `NULL` van primero en orden ascendente).
- **Orden por prioridad** con `CASE` (ALTA → 0, MEDIA → 1, BAJA → 2).
- **Índice compuesto** `(id_usuario, estado)`: la lista de un usuario casi siempre filtra por estado.

## 6. Errores RFC 9457

Formato estándar **Problem Details** (`application/problem+json`): `type` (apunta a [docs/errores.md](docs/errores.md)), `title`, `status`, `detail` e `instance`, más las extensiones `success`, `message` y `data`, para mantener el mismo formato que las respuestas exitosas.

Cada excepción define su `http_status`, `codigo`, `titulo` y, si hace falta, cabeceras (`WWW-Authenticate`, `Retry-After`) como atributos de clase. Un único manejador las convierte.

**Errores de la base de datos en MySQL** (`exceptions/handlers.py`):

- MySQL incluye el nombre de la restricción dentro del mensaje (`Duplicate entry ... for key 'usuarios.uq_usuarios_email'`), así que se extrae con una expresión regular. Gracias a la convención de nombres (`uq_`, `fk_`, `ck_`), el prefijo indica qué tipo de regla falló.
- **Bug encontrado por las pruebas:** PyMySQL informa una restricción `CHECK` violada (error 3819) como `OperationalError` y no como `IntegrityError`, así que la API habría devuelto un 500. Se agregó un manejador para ese caso.

## 7. Migraciones

- Generadas con `alembic revision --autogenerate` y revisadas a mano.
- En CI, `alembic check` falla si alguien cambia un modelo sin crear la migración.
- **Bug encontrado por las pruebas:** el `downgrade` autogenerado intentaba borrar el índice `(id_usuario, estado)`, pero MySQL no lo permite, porque la llave foránea lo está usando (al crear el índice, MySQL elimina el que había creado automáticamente para la FK). Se corrigió borrando directamente la tabla. Solo apareció en la segunda corrida de pruebas, cuando ya había tablas que deshacer.

## 8. Pruebas

- Corren contra **MySQL real** (`taskdb_test`). Las tablas se crean con las migraciones (`downgrade base` + `upgrade head`), así que las migraciones también se prueban.
- Cada prueba corre dentro de una transacción con *savepoint* y se deshace al final: las pruebas no se afectan entre sí.
- Fixtures `ana` y `luis` (dos usuarios con token) para probar el aislamiento.
- Se corrieron 3 veces seguidas para descartar fallos intermitentes.

## 9. Ideas para mejorarlo

- *Refresh tokens* y cierre de sesión con lista de tokens revocados.
- Recuperar la contraseña por correo.
- Etiquetas o categorías para las tareas.
- Límite de peticiones por IP (*rate limiting*) además del bloqueo por cuenta.
