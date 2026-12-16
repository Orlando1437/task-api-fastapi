# Task API

![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=flat&logo=fastapi&logoColor=white)
![Python](https://img.shields.io/badge/Python-3776AB?style=flat&logo=python&logoColor=white)
![MySQL](https://img.shields.io/badge/MySQL-4479A1?style=flat&logo=mysql&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-2496ED?style=flat&logo=docker&logoColor=white)

REST API para gestión de tareas por usuario, construida con FastAPI y MySQL. Permite crear usuarios, asignarles tareas y gestionar el estado de cada tarea.

---

## Stack

| Tecnología | Uso |
|---|---|
| **Python 3.12** | Lenguaje principal |
| **FastAPI** | Framework web / API |
| **SQLAlchemy** | ORM |
| **MySQL 8** | Base de datos |
| **Docker & Docker Compose** | Contenedores |
| **Pydantic v2** | Validación de datos |
| **Passlib + Bcrypt** | Hashing de contraseñas |

---

## Cómo correr el proyecto

### Requisitos previos

- Docker y Docker Compose instalados

### Pasos

1. Clonar el repositorio:

```bash
git clone https://github.com/Orlando1437/task-api-fastapi.git
cd task-api-fastapi
```

2. Crear el archivo `.env` a partir del ejemplo:

```bash
cp .env.example .env
```

3. Levantar los contenedores:

```bash
docker compose up --build
```

4. La API estará disponible en:

```
http://localhost:8000
```

5. Documentación interactiva (Swagger):

```
http://localhost:8000/docs
```

---

## Endpoints

### User

| Método | Ruta | Descripción |
|---|---|---|
| `POST` | `/user/` | Crear usuario |
| `GET` | `/user/` | Listar usuarios |
| `GET` | `/user/{user_name}` | Obtener usuario por username |

### Task

| Método | Ruta | Descripción |
|---|---|---|
| `POST` | `/task/` | Crear tarea (asignada a un usuario) |
| `GET` | `/task/` | Listar todas las tareas |
| `GET` | `/task/{task_id}` | Obtener tarea por ID |
| `PATCH` | `/task/{task_id}/status` | Actualizar estado de tarea |
| `GET` | `/task/user/{user_id}` | Listar tareas de un usuario |

---

## Screenshots (Swagger UI)

> Abrir `http://localhost:8000/docs` una vez levantado el proyecto.

![Swagger UI](./app/docs/swagger-overview.png)

![Task Endpoints](./app/docs/swagger-tasks.png)

![User Endpoints](./app/docs/swagger-users.png)

---

## Docker Compose

El proyecto incluye un `docker-compose.yml` con dos servicios:

```yaml
services:
  api:
    build: .
    container_name: task_api
    env_file:
      - .env
    ports:
      - "8000:8000"
    volumes:
      - .:/app
    depends_on:
      - mysql

  mysql:
    image: mysql:8
    container_name: mysql_task_api
    restart: always
    environment:
      MYSQL_ROOT_PASSWORD: root
      MYSQL_DATABASE: taskdb
    ports:
      - "3307:3306"
    volumes:
      - mysql_data:/var/lib/mysql
```

- La API se reconstruye con hot-reload gracias al volumen montado.
- MySQL expone el puerto `3307` en el host para evitar conflictos con instancias locales.

---

## Estructura del proyecto

```
task-api/
├── app/
│   ├── core/
│   │   ├── database.py        # Conexión SQLAlchemy
│   │   └── security.py        # Hashing de contraseñas
│   ├── dependencies/
│   │   └── database.py        # Dependency Injection (get_db)
│   ├── models/
│   │   ├── task.py            # Modelo Task
│   │   └── user.py            # Modelo User
│   ├── routers/
│   │   ├── task.py            # Endpoints de tareas
│   │   └── user.py            # Endpoints de usuarios
│   ├── schemas/
│   │   ├── task.py            # Schemas Pydantic (Task)
│   │   └── user.py            # Schemas Pydantic (User)
│   └── main.py                # Entry point FastAPI
├── .env.example
├── docker-compose.yml
├── Dockerfile
├── requirements.txt
└── README.md
```

---

## Variables de entorno

| Variable | Descripción | Default |
|---|---|---|
| `DATABASE_URL` | URL de conexión a MySQL | `mysql+pymysql://root:root@mysql:3306/taskdb` |
