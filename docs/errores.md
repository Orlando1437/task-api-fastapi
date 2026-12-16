# Errores de la API (RFC 9457)

Los errores se devuelven como **Problem Details** ([RFC 9457](https://www.rfc-editor.org/rfc/rfc9457)) con el tipo de contenido `application/problem+json`:

```json
{
  "type": "https://github.com/Orlando1437/task-api-fastapi/blob/main/docs/errores.md#tarea-no-encontrada",
  "title": "Tarea no encontrada",
  "status": 404,
  "detail": "La tarea 15 no existe.",
  "instance": "/api/tareas/15",
  "success": false,
  "message": "La tarea 15 no existe.",
  "data": null
}
```

| Campo | Qué es |
|---|---|
| `type` | Identifica el tipo de error: apunta a su sección en este documento. |
| `title` | Nombre corto del tipo de error. |
| `status` | Código HTTP. |
| `detail` | Explicación de este caso, lista para mostrar al usuario. |
| `instance` | Ruta que produjo el error. |
| `success`, `message`, `data` | Extensiones: mismo formato `{success, message, data}` que las respuestas exitosas (`message` = `detail`). |

Los errores del framework (ruta inexistente, método no permitido, error interno) usan `"type": "about:blank"` y el nombre del estado HTTP como `title`, como indica el RFC.

---

## datos-invalidos

**422.** Algún dato no cumple las reglas. `detail` indica el primer campo con problema (`"password: La contraseña debe tener al menos 8 caracteres."`); `data.errores` trae la lista completa.

## no-autenticado

**401.** Falta la cabecera `Authorization: Bearer <token>`. Incluye la cabecera `WWW-Authenticate: Bearer`.

## token-invalido

**401.** El token venció, fue alterado o el usuario ya no está activo. Hay que volver a iniciar sesión.

## credenciales-invalidas

**401.** Usuario o contraseña incorrectos. El mensaje es el mismo si el usuario no existe, para no revelar qué cuentas existen. También se usa cuando la contraseña actual no coincide al cambiarla.

## usuario-bloqueado

**429.** Demasiados intentos fallidos seguidos (`LOGIN_MAX_INTENTOS`, 5 por defecto). La cuenta queda bloqueada `LOGIN_BLOQUEO_MINUTOS` (15). `data.minutos` y la cabecera `Retry-After` indican cuánto falta.

## usuario-duplicado

**409.** Ya existe una cuenta con ese usuario o correo. `data.campo` dice cuál (`usuario` o `email`).

## tarea-no-encontrada

**404.** La tarea no existe **o es de otro usuario**: las dos situaciones responden igual, para no revelar que la tarea existe.

## tarea-anulada

**409.** Se intentó editar una tarea anulada. Primero hay que reactivarla con `PATCH /api/tareas/{id}/estado`.

## conflicto

**409.** Los datos chocan con una restricción de la base de datos (único, llave foránea o `CHECK`). `data.restriccion` indica cuál.
