from fastapi import FastAPI
from .routers import task, user
from app.models.user import User
from app.models.task import Task
from app.core.database import Base, engine

app = FastAPI(
    title="Task API",
    description="Professional Task Management API",
    version="1.0.0"
)
Base.metadata.create_all(bind=engine)
app.include_router(task.router)
app.include_router(user.router)

@app.get("/")
def root():
    return {
        "message": "Task API funcionando"
    }